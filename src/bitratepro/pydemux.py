import glob
import io
import os
from os import O_NONBLOCK, O_RDONLY, close as os_close, open as os_open
from os.path import exists
import select
import struct
import threading
from time import monotonic
from enigma import eConsoleAppContainer, eTimer

try:
	import fcntl
except ImportError:
	fcntl = None

try:
	from os import uname as os_uname
except ImportError:
	os_uname = None

DMX_IN_FRONTEND = 0
DMX_OUT_TAP = 1
DMX_OUT_TSDEMUX_TAP = 3
DMX_PES_OTHER = 20
DMX_IMMEDIATE_START = 4


def _find_native_helper():
	if os_uname is None:
		return None
	machine = os_uname().machine.lower()
	if "aarch64" in machine or "arm64" in machine:
		name = "bitratepro_calc_aarch64"
	elif "arm" in machine:
		name = "bitratepro_calc_armv7l"
	elif "mips" in machine:
		name = "bitratepro_calc_mipsel"
	else:
		return None
	path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin", name)
	if os.path.isfile(path) and os.access(path, os.X_OK):
		return path
	return None


def _get_dmx_ioctls():
	machine = os_uname().machine.lower() if os_uname is not None else ""
	pkt_size = struct.calcsize("@HIIII")
	if any(arch in machine for arch in ("mips", "ppc", "powerpc", "sparc")):
		ioc_none, ioc_write, dir_shift = 1, 4, 29
	else:
		ioc_none, ioc_write, dir_shift = 0, 1, 30
	dmx_stop = (ioc_none << dir_shift) | (ord("o") << 8) | 42
	dmx_set_pes = (ioc_write << dir_shift) | (pkt_size << 16) | (ord("o") << 8) | 44
	dmx_set_buf = (ioc_none << dir_shift) | (ord("o") << 8) | 45
	dmx_add_pid = (ioc_write << dir_shift) | (2 << 16) | (ord("o") << 8) | 51
	return dmx_stop, dmx_set_pes, dmx_set_buf, dmx_add_pid


def _list_demux_devices():
	devs = []
	for path in glob.glob("/dev/dvb/adapter*/demux*"):
		tail = path.rsplit("/", 1)[-1]
		if not tail.startswith("demux") or not tail[5:].isdigit():
			continue
		devs.append(path)
	devs.sort(key=lambda p: (p.split("/")[3], int(p.rsplit("demux", 1)[-1])))
	return devs[:8]


def _mode_name(out_mode):
	if out_mode == DMX_OUT_TSDEMUX_TAP:
		return "TSDEMUX_TAP"
	if out_mode == DMX_OUT_TAP:
		return "TAP"
	return f"MODE_{out_mode}"


def _bind_signal(sig, fn):
	if hasattr(sig, "append"):
		sig.append(fn)
		return None
	if hasattr(sig, "get"):
		sig.get().append(fn)
		return None
	if hasattr(sig, "connect"):
		return sig.connect(fn)
	return None


_REAPING_CONTAINERS = {}


def _retire_console(con, on_data, on_closed):
	if con is None:
		return
	try:
		_unbind_signal(con.dataAvail, on_data)
		_unbind_signal(con.appClosed, on_closed)
	except Exception:
		pass
	key = id(con)
	entry = {"con": con, "timer": None, "conn": None}
	_REAPING_CONTAINERS[key] = entry

	def _reaped(retval=0):
		rec = _REAPING_CONTAINERS.pop(key, None)
		if not rec:
			return
		tm = rec.get("timer")
		if tm is not None:
			try:
				tm.stop()
			except Exception:
				pass
			try:
				if hasattr(tm, "callback") and _reaped in tm.callback:
					tm.callback.remove(_reaped)
			except Exception:
				pass
		c = rec.get("con")
		if c is not None:
			try:
				_unbind_signal(c.appClosed, _reaped)
			except Exception:
				pass
		rec.clear()

	try:
		_bind_signal(con.appClosed, _reaped)
	except Exception:
		pass
	try:
		con.sendCtrlC()
	except Exception:
		pass
	try:
		con.kill()
	except Exception:
		pass
	# Safety fallback: release container if appClosed never fires after 3s
	try:
		t = eTimer()
		entry["timer"] = t
		entry["conn"] = _bind_signal(t.timeout, _reaped) if not hasattr(t, "callback") else _bind_signal(t.callback, _reaped)
		t.start(3000, True)
	except Exception:
		pass


def _unbind_signal(sig, fn):
	try:
		if hasattr(sig, "remove") and fn in sig:
			sig.remove(fn)
		elif hasattr(sig, "get") and fn in sig.get():
			sig.get().remove(fn)
	except (ValueError, TypeError):
		pass


class PyBitrateCalculator:
	def __init__(self, pid, dvbnamespace, tsid, onid, refreshinterval, buffer_size, payload_only=True):
		self.callback = []
		self.active = False
		buf_sz = max(32768, int(buffer_size or 65536))
		tap_buf = min(buf_sz, 65536) if buf_sz <= 262144 else min(buf_sz, 524288)
		self._cfg = {
			"pid": pid,
			"interval": max(250, int(refreshinterval or 1000)),
			"buf_size": buf_sz,
			"tap_buf": tap_buf,
			"cand_idx": 0,
			"candidates": self._build_candidates(buf_sz, tap_buf),
			"empty_ticks": 0,
			"scale": 1.0,
			"payload_only": bool(payload_only),
			"got_data": False,
			"last_dev": "-",
			"last_mode": "-",
			"last_buf": 0,
			"last_error": "",
		}
		self._rt = {"fd": -1, "bytes": 0, "ts": monotonic(), "thread": None, "stop_ev": threading.Event()}
		self._con = None
		self._con_conns = []
		self._line_buf = ""
		self._timer = {"obj": eTimer(), "conn": None}

		if not (0 <= pid < 0x1FFF or pid == 0x2000):
			self._cfg["last_error"] = "invalid pid"
			return

		if self._try_start_native():
			self.active = True
			return

		if fcntl is None:
			self._cfg["last_error"] = "no fcntl"
			return

		if self._open_next_candidate(0):
			self.active = True
			self._bind_and_start_timer()

	def _try_start_native(self):
		helper = _find_native_helper()
		if not helper:
			return False
		try:
			con = eConsoleAppContainer()
			self._con = con
			self._line_buf = ""
			self._con_conns = [
				_bind_signal(con.dataAvail, self._on_console_data),
				_bind_signal(con.appClosed, self._on_console_closed),
			]
			self._cfg["last_mode"] = "NATIVE"
			self._cfg["last_buf"] = self._cfg["buf_size"]
			pay_flag = 1 if self._cfg["payload_only"] else 0
			cmd = f"exec {helper} single {self._cfg['pid']} {self._cfg['interval']} {self._cfg['buf_size']} {pay_flag}"
			ret = con.execute(cmd)
			if ret != 0:
				self._close_console()
				return False
			return True
		except Exception as exc:
			self._cfg["last_error"] = str(exc)
			self._close_console()
			return False

	def _on_console_data(self, data):
		if not self.active:
			return
		if isinstance(data, bytes):
			data = data.decode("utf-8", "ignore")
		self._line_buf += data
		while "\n" in self._line_buf:
			line, self._line_buf = self._line_buf.split("\n", 1)
			parts = line.strip().split()
			if not parts:
				continue
			if parts[0] == "RATE" and len(parts) >= 4:
				try:
					kbps = int(parts[1])
				except ValueError:
					continue
				self._cfg["last_dev"] = parts[2]
				self._cfg["last_mode"] = parts[3]
				self._cfg["got_data"] = self._cfg["got_data"] or kbps > 0
				for cb in list(self.callback):
					cb(kbps, 1)
			elif parts[0] == "ERR":
				self._cfg["last_error"] = " ".join(parts[1:])

	def _on_console_closed(self, retval):
		pass

	def _close_console(self):
		con = self._con
		self._con = None
		_retire_console(con, self._on_console_data, self._on_console_closed)
		self._con_conns = []
		self._line_buf = ""

	def get_diag(self):
		return {
			"pid": self._cfg["pid"],
			"dev": self._cfg["last_dev"],
			"mode": self._cfg["last_mode"],
			"buf_size": self._cfg["last_buf"],
			"got_data": self._cfg["got_data"],
			"scale": round(self._cfg["scale"], 4),
			"error": self._cfg["last_error"],
		}

	@staticmethod
	def _build_candidates(buf_sz, tap_buf):
		cands = []
		for dev_path in _list_demux_devices():
			if not exists(dev_path):
				continue
			cands.append((dev_path, DMX_OUT_TSDEMUX_TAP, buf_sz))
			cands.append((dev_path, DMX_OUT_TAP, tap_buf))
		return cands

	def _try_open_candidate(self, dev_path, out_mode, buf_size, dmx_set_buf, dmx_set_pes):
		fd = -1
		try:
			fd = os_open(dev_path, O_RDONLY | O_NONBLOCK)
			try:
				fcntl.ioctl(fd, dmx_set_buf, buf_size)
			except OSError:
				pass
			params = struct.pack(
				"@HIIII",
				self._cfg["pid"],
				DMX_IN_FRONTEND,
				out_mode,
				DMX_PES_OTHER,
				DMX_IMMEDIATE_START,
			)
			fcntl.ioctl(fd, dmx_set_pes, params)
			if out_mode == DMX_OUT_TSDEMUX_TAP and self._cfg["payload_only"]:
				self._cfg["scale"] = 184.0 / 188.0
			else:
				self._cfg["scale"] = 1.0
			self._cfg["last_dev"] = dev_path
			self._cfg["last_mode"] = _mode_name(out_mode)
			self._cfg["last_buf"] = buf_size
			self._cfg["last_error"] = ""
			return fd
		except OSError as exc:
			self._cfg["last_error"] = str(exc)
			if fd >= 0:
				try:
					os_close(fd)
				except OSError:
					pass
		return -1

	def _open_next_candidate(self, start_idx):
		_, dmx_set_pes, dmx_set_buf, _ = _get_dmx_ioctls()
		cands = self._cfg["candidates"]
		for idx in range(start_idx, len(cands)):
			dev_path, out_mode, buf_size = cands[idx]
			fd = self._try_open_candidate(dev_path, out_mode, buf_size, dmx_set_buf, dmx_set_pes)
			if fd >= 0:
				self._cfg["cand_idx"] = idx
				self._cfg["empty_ticks"] = 0
				self._start_reader_thread(fd)
				return True
		return False

	def _start_reader_thread(self, fd):
		self._rt["stop_ev"].clear()
		self._rt["fd"] = fd
		self._rt["bytes"] = 0
		self._rt["ts"] = monotonic()
		worker = threading.Thread(target=self._reader_loop, args=(fd, self._rt["stop_ev"]), daemon=True)
		self._rt["thread"] = worker
		worker.start()

	def _reader_loop(self, fd, stop_ev):
		buf = bytearray(262144)
		mv = memoryview(buf)
		fio = io.FileIO(fd, "rb", closefd=False)
		sel = select.select
		try:
			while not stop_ev.is_set():
				ready, _, _ = sel([fd], [], [], 0.5)
				if not ready:
					continue
				got = 0
				while not stop_ev.is_set():
					n = fio.readinto(mv)
					if not n:
						break
					got += n
				if got:
					self._rt["bytes"] += got
					stop_ev.wait(0.05)
		except (OSError, ValueError):
			pass
		finally:
			try:
				fio.close()
			except OSError:
				pass

	def _close_demux(self):
		self._rt["stop_ev"].set()
		self._close_console()
		fd = self._rt["fd"]
		self._rt["fd"] = -1
		if fd >= 0:
			if fcntl is not None:
				dmx_stop, _, _, _ = _get_dmx_ioctls()
				try:
					fcntl.ioctl(fd, dmx_stop, 0)
				except OSError:
					pass
			try:
				os_close(fd)
			except OSError:
				pass
		worker = self._rt["thread"]
		if worker is not None and worker.is_alive():
			worker.join(timeout=0.3)
		self._rt["thread"] = None

	def _bind_and_start_timer(self):
		timer = self._timer["obj"]
		if hasattr(timer, "callback"):
			timer.callback.append(self._on_timeout)
		elif hasattr(timer, "timeout"):
			self._timer["conn"] = timer.timeout.connect(self._on_timeout)
		timer.start(self._cfg["interval"], False)

	def _on_timeout(self):
		if not self.active:
			return
		now = monotonic()
		elapsed = now - self._rt["ts"]
		byte_count = self._rt["bytes"]
		self._rt["bytes"] = 0
		self._rt["ts"] = now

		if byte_count == 0:
			self._cfg["empty_ticks"] += 1
			next_idx = self._cfg["cand_idx"] + 1
			if not self._cfg["got_data"] and self._cfg["empty_ticks"] >= 2 and next_idx < len(self._cfg["candidates"]):
				self._close_demux()
				if self._open_next_candidate(next_idx):
					return
		else:
			self._cfg["empty_ticks"] = 0
			self._cfg["got_data"] = True

		if elapsed > 0 and (byte_count > 0 or self._cfg["got_data"]):
			scaled_bytes = byte_count * self._cfg["scale"]
			kbps = int(round((scaled_bytes * 8.0) / (elapsed * 1000.0)))
			for cb in list(self.callback):
				cb(kbps, 1)
		elif not self._cfg["got_data"] and self._cfg["cand_idx"] + 1 >= len(self._cfg["candidates"]):
			for cb in list(self.callback):
				cb(0, 1)

	def stop(self):
		self.active = False
		timer = self._timer["obj"]
		timer.stop()
		if hasattr(timer, "callback") and self._on_timeout in timer.callback:
			timer.callback.remove(self._on_timeout)
		self._timer["conn"] = None
		self._close_demux()
		del self.callback[:]


class PyMultiPidCalculator:
	"""Single-FD TS demux reader using DMX_ADD_PID (native C helper via eConsoleAppContainer with Python fallback)."""

	def __init__(self, pids, refreshinterval=1000, buffer_size=524288, payload_only=True):
		self.callback = []
		self.active = False
		clean_pids = []
		for p in pids:
			try:
				ip = int(p)
			except (TypeError, ValueError):
				continue
			if 0 <= ip < 0x1FFF and ip not in clean_pids:
				clean_pids.append(ip)
		self._pids = clean_pids
		self._interval = max(250, int(refreshinterval or 1000))
		self._buf_size = max(65536, int(buffer_size or 524288))
		self._payload_only = bool(payload_only)
		self._scale = (184.0 / 188.0) if payload_only else 1.0
		self._lock = threading.Lock()
		self._counts = {p: 0 for p in clean_pids}
		self._ts = monotonic()
		self._fd = -1
		self._con = None
		self._con_conns = []
		self._line_buf = ""
		self._stop_ev = threading.Event()
		self._thread = None
		self._timer = {"obj": eTimer(), "conn": None}
		self._diag = {"dev": "-", "mode": "MULTI_TS", "buf_size": self._buf_size, "error": "", "got_data": False}

		if not clean_pids:
			self._diag["error"] = "no pids"
			return

		if self._try_start_native():
			self.active = True
			return

		if fcntl is not None and self._open_multi():
			self.active = True
			timer = self._timer["obj"]
			if hasattr(timer, "callback"):
				timer.callback.append(self._on_timeout)
			elif hasattr(timer, "timeout"):
				self._timer["conn"] = timer.timeout.connect(self._on_timeout)
			timer.start(self._interval, False)

	def _try_start_native(self):
		helper = _find_native_helper()
		if not helper:
			return False
		try:
			con = eConsoleAppContainer()
			self._con = con
			self._line_buf = ""
			self._con_conns = [
				_bind_signal(con.dataAvail, self._on_console_data),
				_bind_signal(con.appClosed, self._on_console_closed),
			]
			self._diag["mode"] = "NATIVE-MULTI_TS"
			pay_flag = 1 if self._payload_only else 0
			pids_arg = " ".join(str(p) for p in self._pids)
			cmd = f"exec {helper} multi {self._interval} {self._buf_size} {pay_flag} {pids_arg}"
			ret = con.execute(cmd)
			if ret != 0:
				self._close_console()
				return False
			return True
		except Exception as exc:
			self._diag["error"] = str(exc)
			self._close_console()
			return False

	def _on_console_data(self, data):
		if not self.active:
			return
		if isinstance(data, bytes):
			data = data.decode("utf-8", "ignore")
		self._line_buf += data
		while "\n" in self._line_buf:
			line, self._line_buf = self._line_buf.split("\n", 1)
			raw = line.strip()
			if raw.startswith("MULTI "):
				body = raw[6:]
				dev = "-"
				if " | " in body:
					body, dev = body.split(" | ", 1)
				rates = {}
				for tok in body.split():
					if ":" in tok:
						ps, ks = tok.split(":", 1)
						try:
							rates[int(ps)] = int(ks)
						except ValueError:
							pass
				self._diag["dev"] = dev
				self._diag["got_data"] = self._diag["got_data"] or any(v > 0 for v in rates.values())
				for cb in list(self.callback):
					cb(rates, 1)
			elif raw.startswith("ERR"):
				self._diag["error"] = raw[4:].strip()

	def _on_console_closed(self, retval):
		pass

	def _close_console(self):
		con = self._con
		self._con = None
		_retire_console(con, self._on_console_data, self._on_console_closed)
		self._con_conns = []
		self._line_buf = ""

	def get_diag(self):
		return dict(self._diag, pids=list(self._pids), scale=round(self._scale, 4))

	def _open_multi(self):
		_, dmx_set_pes, dmx_set_buf, dmx_add_pid = _get_dmx_ioctls()
		for dev_path in _list_demux_devices():
			if not exists(dev_path):
				continue
			fd = -1
			try:
				fd = os_open(dev_path, O_RDONLY | O_NONBLOCK)
				try:
					fcntl.ioctl(fd, dmx_set_buf, self._buf_size)
				except OSError:
					pass
				params = struct.pack(
					"@HIIII",
					self._pids[0],
					DMX_IN_FRONTEND,
					DMX_OUT_TSDEMUX_TAP,
					DMX_PES_OTHER,
					DMX_IMMEDIATE_START,
				)
				fcntl.ioctl(fd, dmx_set_pes, params)
				for extra_pid in self._pids[1:]:
					fcntl.ioctl(fd, dmx_add_pid, struct.pack("@H", extra_pid))
				self._diag["dev"] = dev_path
				self._diag["error"] = ""
				self._fd = fd
				self._ts = monotonic()
				self._stop_ev.clear()
				self._thread = threading.Thread(target=self._reader_loop, args=(fd, self._stop_ev), daemon=True)
				self._thread.start()
				return True
			except OSError as exc:
				self._diag["error"] = str(exc)
				if fd >= 0:
					try:
						os_close(fd)
					except OSError:
						pass
		return False

	def _reader_loop(self, fd, stop_ev):
		buf = bytearray()
		raw = bytearray(262144)
		mv = memoryview(raw)
		fio = io.FileIO(fd, "rb", closefd=False)
		sel = select.select
		pid_set = frozenset(self._pids)
		try:
			while not stop_ev.is_set():
				ready, _, _ = sel([fd], [], [], 0.5)
				if not ready:
					continue
				local = {}
				while not stop_ev.is_set():
					rd = fio.readinto(mv)
					if not rd:
						break
					buf.extend(mv[:rd])
				n = len(buf)
				if n >= 188:
					idx = 0
					end = n - 188
					while idx <= end:
						if buf[idx] != 0x47:
							nxt = buf.find(0x47, idx + 1)
							if nxt < 0:
								idx = n
								break
							idx = nxt
							continue
						pid = ((buf[idx + 1] & 0x1F) << 8) | buf[idx + 2]
						if pid in pid_set:
							local[pid] = local.get(pid, 0) + 188
						idx += 188
					del buf[:idx]
				if local:
					with self._lock:
						for pid, cnt in local.items():
							self._counts[pid] = self._counts.get(pid, 0) + cnt
				stop_ev.wait(0.06)
		except (OSError, ValueError):
			pass
		finally:
			try:
				fio.close()
			except OSError:
				pass

	def _on_timeout(self):
		if not self.active:
			return
		now = monotonic()
		elapsed = now - self._ts
		self._ts = now
		with self._lock:
			snap = dict(self._counts)
			for p in self._counts:
				self._counts[p] = 0
		if elapsed <= 0:
			return
		rates = {}
		got_any = False
		for pid, byte_cnt in snap.items():
			if byte_cnt > 0:
				got_any = True
			rates[pid] = int(round((byte_cnt * self._scale * 8.0) / (elapsed * 1000.0)))
		if got_any:
			self._diag["got_data"] = True
		for cb in list(self.callback):
			cb(rates, 1)

	def stop(self):
		self.active = False
		timer = self._timer["obj"]
		timer.stop()
		if hasattr(timer, "callback") and self._on_timeout in timer.callback:
			timer.callback.remove(self._on_timeout)
		self._timer["conn"] = None
		self._stop_ev.set()
		self._close_console()
		fd = self._fd
		self._fd = -1
		if fd >= 0:
			if fcntl is not None:
				dmx_stop, _, _, _ = _get_dmx_ioctls()
				try:
					fcntl.ioctl(fd, dmx_stop, 0)
				except OSError:
					pass
			try:
				os_close(fd)
			except OSError:
				pass
		if self._thread is not None and self._thread.is_alive():
			self._thread.join(timeout=0.3)
		self._thread = None
		del self.callback[:]

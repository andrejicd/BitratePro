import glob
from os import O_NONBLOCK, O_RDONLY, close as os_close, open as os_open, read as os_read
from os.path import exists
import select
import struct
import threading
from time import monotonic
from enigma import eTimer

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
	return dmx_stop, dmx_set_pes, dmx_set_buf


def _list_demux_devices():
	devs = []
	for path in glob.glob("/dev/dvb/adapter*/demux*"):
		tail = path.rsplit("/", 1)[-1]
		if not tail.startswith("demux") or not tail[5:].isdigit():
			continue
		devs.append(path)
	devs.sort(key=lambda p: (p.split("/")[3], int(p.rsplit("demux", 1)[-1])))
	return devs[:8]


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
		}
		self._rt = {"fd": -1, "bytes": 0, "ts": monotonic(), "thread": None, "stop_ev": threading.Event()}
		self._timer = {"obj": eTimer(), "conn": None}

		if fcntl is None or not (0 <= pid < 0x1FFF):
			return

		if self._open_next_candidate(0):
			self.active = True
			self._bind_and_start_timer()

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
			return fd
		except OSError:
			if fd >= 0:
				try:
					os_close(fd)
				except OSError:
					pass
		return -1

	def _open_next_candidate(self, start_idx):
		_, dmx_set_pes, dmx_set_buf = _get_dmx_ioctls()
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
		while not stop_ev.is_set():
			try:
				ready, _, _ = select.select([fd], [], [], 0.2)
				if not ready:
					continue
				while not stop_ev.is_set():
					chunk = os_read(fd, 65536)
					if not chunk:
						break
					self._rt["bytes"] += len(chunk)
			except BlockingIOError:
				continue
			except (OSError, ValueError):
				break

	def _close_demux(self):
		self._rt["stop_ev"].set()
		fd = self._rt["fd"]
		self._rt["fd"] = -1
		if fd >= 0:
			if fcntl is not None:
				dmx_stop, _, _ = _get_dmx_ioctls()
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

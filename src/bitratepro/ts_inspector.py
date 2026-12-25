from enigma import getDesktop, iServiceInformation
from Components.ActionMap import ActionMap
from Components.Label import Label
from Screens.Screen import Screen

from . import __author__, __version__
from .i18n import CFG, tr
from .pydemux import PyBitrateCalculator, PyMultiPidCalculator
from .skins import build_ts_inspector_skin

MAX_VALID_PID = 0x1FFF
FULL_TS_PID = 0x2000


def _collect_service_pids(service):
	s_info = service.info() if service else None
	vpid = s_info.getInfo(iServiceInformation.sVideoPID) if s_info else -1
	apid = s_info.getInfo(iServiceInformation.sAudioPID) if s_info else -1
	pcr_pid = s_info.getInfo(iServiceInformation.sPCRPID) if (s_info and hasattr(iServiceInformation, "sPCRPID")) else -1
	txt_pid = s_info.getInfo(iServiceInformation.sTXTPID) if (s_info and hasattr(iServiceInformation, "sTXTPID")) else -1
	sub_pids = []
	try:
		sub = service.subtitle() if (service and hasattr(service, "subtitle")) else None
		slist = sub.getSubtitleList() if (sub and hasattr(sub, "getSubtitleList")) else []
		for item in slist or []:
			if isinstance(item, (list, tuple)) and len(item) >= 2:
				pid = int(item[1])
				if 0 < pid < MAX_VALID_PID and pid not in sub_pids:
					sub_pids.append(pid)
	except (AttributeError, RuntimeError, TypeError, ValueError):
		pass
	name = s_info.getName() if s_info else "Unknown"
	return name, vpid, apid, pcr_pid, txt_pid, sub_pids[:3]


class BitrateProTsInspector(Screen):
	def __init__(self, session):
		desktop = getDesktop(0)
		desktop_w = desktop.size().width() if desktop else 1920
		self.skin = build_ts_inspector_skin(desktop_w, CFG.transparency.value)
		Screen.__init__(self, session)
		self.skinName = "BitrateProTsInspector"

		self["ts_title"] = Label(tr("ts_title"))
		self["ts_ch"] = Label("")
		self["ts_body"] = Label(tr("waiting"))
		self["ts_hint"] = Label(tr("ts_hint"))

		self["tsActions"] = ActionMap(
			["OkCancelActions", "ColorActions"],
			{
				"cancel": self.exitScreen,
				"ok": self.exitScreen,
				"red": self.exitScreen,
				"green": self.resetData,
			},
			-2,
		)
		self._multi = None
		self._tp_calc = None
		self._pids = {}
		self._rates = {}
		self._tp_kbps = None
		self._tp_peak = 0
		self._ch_name = ""
		self.onLayoutFinish.append(self._start)
		self.onClose.append(self._stop)

	def _start(self):
		service = self.session.nav.getCurrentService()
		if not service:
			self["ts_body"].setText(tr("no_service"))
			return
		name, vpid, apid, pcr_pid, txt_pid, sub_pids = _collect_service_pids(service)
		self._ch_name = name
		self["ts_ch"].setText(name)
		entries = []
		if 0 < vpid < MAX_VALID_PID:
			entries.append(("Video", vpid))
		if 0 < apid < MAX_VALID_PID:
			entries.append(("Audio", apid))
		if 0 < pcr_pid < MAX_VALID_PID and pcr_pid != vpid:
			entries.append(("PCR", pcr_pid))
		elif 0 < pcr_pid < MAX_VALID_PID:
			self._pids["PCR_SHARED"] = pcr_pid
		if 0 < txt_pid < MAX_VALID_PID:
			entries.append(("Teletext (TTX)", txt_pid))
		for idx, spid in enumerate(sub_pids):
			entries.append((f"Subtitle #{idx + 1}", spid))
		self._pids["entries"] = entries

		all_pids = [pid for _, pid in entries]
		if all_pids:
			self._multi = PyMultiPidCalculator(all_pids, 1000, 524288, payload_only=True)
			if self._multi.active:
				self._multi.callback.append(self._on_multi)
			else:
				self._multi.stop()
				self._multi = None

		self._tp_calc = PyBitrateCalculator(FULL_TS_PID, 0, 0, 0, 1000, 2 * 1024 * 1024, payload_only=False)
		if self._tp_calc.active:
			self._tp_calc.callback.append(self._on_tp)
		else:
			self._tp_calc.stop()
			self._tp_calc = None
		self._render()

	def _stop(self):
		if self._multi is not None:
			self._multi.stop()
			self._multi = None
		if self._tp_calc is not None:
			self._tp_calc.stop()
			self._tp_calc = None

	def resetData(self):
		self._rates.clear()
		self._tp_kbps = None
		self._tp_peak = 0
		self._render()

	def _on_multi(self, rates, status):
		if status and isinstance(rates, dict):
			self._rates.update(rates)
			self._render()

	def _on_tp(self, kbps, status):
		if status:
			self._tp_kbps = kbps
			if kbps > self._tp_peak:
				self._tp_peak = kbps
			self._render()

	def _render(self):
		entries = self._pids.get("entries", [])
		lines = []
		ch_total = 0
		seen_pids = set()
		for label, pid in entries:
			val = self._rates.get(pid)
			if val is not None and pid not in seen_pids:
				ch_total += val
				seen_pids.add(pid)
			val_s = f"{val} kbit/s" if val is not None else "---"
			lines.append(f"{label:<16} PID {pid:<5} (0x{pid:04X})   {val_s}")
		if "PCR_SHARED" in self._pids:
			pid = self._pids["PCR_SHARED"]
			lines.append(f"{'PCR (shared)':<16} PID {pid:<5} (0x{pid:04X})   with Video")
		if not entries:
			lines.append("No active DVB PIDs found on this service.")

		lines.append("")
		lines.append("------------------------------------------------------")
		lines.append(f"{'Channel Sum':<28} {ch_total} kbit/s ({ch_total / 1000.0:.2f} Mbit/s)")
		if self._tp_kbps is not None and self._tp_kbps > 0:
			share = min(100.0, (ch_total * 100.0) / self._tp_kbps) if ch_total > 0 else 0.0
			lines.append(f"{'Transponder TS (0x2000)':<28} {self._tp_kbps} kbit/s ({self._tp_kbps / 1000.0:.2f} Mbit/s)")
			lines.append(f"{'Channel share of TP':<28} {share:.1f}%  (TP peak: {self._tp_peak / 1000.0:.2f} Mbit/s)")
		else:
			lines.append(f"{'Transponder TS (0x2000)':<28} {tr('waiting') if self._tp_calc else 'N/A (driver limit)'}")
		lines.append("")
		lines.append(f"BitratePro v{__version__} by {__author__}")
		self["ts_body"].setText("\n".join(lines))

	def exitScreen(self):
		self.close()

from time import monotonic
from enigma import eTimer, iPlayableService
from Screens.InfoBar import InfoBar

from .i18n import CFG


class AutoShowManager:
	instance = None

	def __init__(self, session, screen_cls):
		self.session = session
		self._screen_cls = screen_cls
		self._dlg = {"obj": None, "mode": None, "deadline": 0.0, "last_ref": None}
		self._timers = {"open": eTimer(), "poll": eTimer(), "conns": []}
		self._bind(self._timers["open"], self._open_overlay)
		self._bind(self._timers["poll"], self._poll)
		try:
			session.nav.event.append(self._on_nav_event)
		except Exception:
			pass
		try:
			ref = session.nav.getCurrentlyPlayingServiceReference()
			self._dlg["last_ref"] = ref.toString() if ref else None
		except Exception:
			pass
		self._timers["poll"].start(300, False)
		AutoShowManager.instance = self

	def _bind(self, timer, func):
		if hasattr(timer, "callback"):
			timer.callback.append(func)
		else:
			self._timers["conns"].append(timer.timeout.connect(func))

	def _infobar_visible(self):
		ib = InfoBar.instance
		if ib is None:
			return False
		if getattr(self.session, "current_dialog", None) is not ib:
			return False
		inst = getattr(ib, "instance", None)
		if inst is not None:
			return bool(inst.isVisible())
		return bool(getattr(ib, "shown", False))

	def _on_nav_event(self, event):
		if event == iPlayableService.evEnd:
			self._dlg["last_ref"] = None
			self.remove()
			return
		if event != iPlayableService.evStart or CFG.auto_show.value == "off":
			return
		if isinstance(self.session.current_dialog, self._screen_cls):
			return
		ref = self.session.nav.getCurrentlyPlayingServiceReference()
		self._dlg["last_ref"] = ref.toString() if ref else None
		self._timers["open"].start(800, True)

	def _ensure_overlay(self):
		mode = CFG.auto_show.value if CFG.auto_show.value in ("compact", "medium") else "dashboard"
		if self._dlg["obj"] is not None and self._dlg["mode"] != mode:
			self.remove()
		if self._dlg["obj"] is None:
			ref = self.session.nav.getCurrentlyPlayingServiceReference()
			path = (ref.getPath() or "") if ref else ""
			if not ref or (path and "://" not in path):
				return None
			dlg = self.session.instantiateDialog(self._screen_cls, view_mode=mode, overlay=True)
			dlg.shown = False
			self._dlg["obj"] = dlg
			self._dlg["mode"] = mode
		return self._dlg["obj"]

	def _open_overlay(self):
		if CFG.auto_show.value == "off":
			self.remove()
			return
		if isinstance(self.session.current_dialog, self._screen_cls):
			self.remove()
			return
		dlg = self._ensure_overlay()
		if dlg is None:
			return
		if hasattr(dlg, "_start_monitoring"):
			dlg._start_monitoring(force_reset=True)
		dur_cfg = CFG.auto_duration.value
		if dur_cfg in ("infobar", "0"):
			self._dlg["deadline"] = 0.0
		else:
			self._dlg["deadline"] = monotonic() + int(dur_cfg)
		self._poll()

	def _poll(self):
		if CFG.auto_show.value == "off" or isinstance(self.session.current_dialog, self._screen_cls):
			self.remove()
			return
		ref = self.session.nav.getCurrentlyPlayingServiceReference()
		ref_str = ref.toString() if ref else None
		if ref_str != self._dlg["last_ref"]:
			prev = self._dlg["last_ref"]
			self._dlg["last_ref"] = ref_str
			if not ref_str:
				self.remove()
				return
			if prev is not None:
				self._timers["open"].start(800, True)

		dur_cfg = CFG.auto_duration.value
		ib_vis = self._infobar_visible()

		if dur_cfg == "infobar":
			if not ib_vis:
				self.remove()
				return
			dlg = self._ensure_overlay()
		else:
			dlg = self._dlg["obj"]
			if dlg is None:
				return
			if self._dlg["deadline"] and monotonic() >= self._dlg["deadline"]:
				self.remove()
				return

		if dlg is None:
			return
		inst = dlg.instance
		if ib_vis or dur_cfg != "infobar":
			if inst is not None and not inst.isVisible():
				dlg.shown = False
				dlg.show()
				inst.show()
		elif inst is not None and inst.isVisible():
			dlg.hide()

	def remove(self):
		self._timers["open"].stop()
		dlg = self._dlg["obj"]
		self._dlg["obj"] = None
		self._dlg["mode"] = None
		self._dlg["deadline"] = 0.0
		if dlg is not None:
			if hasattr(dlg, "_cleanup"):
				dlg._cleanup()
			try:
				dlg.hide()
			except Exception:
				pass
			try:
				self.session.deleteDialog(dlg)
			except Exception:
				pass

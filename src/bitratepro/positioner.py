from enigma import ePoint, getDesktop
from Components.ActionMap import ActionMap
from Components.config import configfile
from Components.Label import Label
from Components.ProgressBar import ProgressBar
from Screens.Screen import Screen

from .i18n import CFG, tr
from .skins import _medium_metrics, _mini_metrics, build_medium_skin, build_mini_skin


class BitrateProPositioner(Screen):
	def __init__(self, session, target_mode="compact"):
		desktop = getDesktop(0)
		dw = desktop.size().width() if desktop else 1920
		dh = desktop.size().height() if desktop else 1080
		self._mode = target_mode if target_mode in ("compact", "medium") else "compact"
		self._bounds = {"dw": dw, "dh": dh, "x": 0, "y": 0, "w": 0, "h": 0}

		if self._mode == "compact":
			cpos = (CFG.mini_x.value, CFG.mini_y.value)
			metrics = _mini_metrics(dw, dh, CFG.osd_position.value, overlay=True, custom_pos=cpos)
			self.skin = build_mini_skin(dw, dh, CFG.osd_position.value, CFG.transparency.value, overlay=True, custom_pos=cpos)
			self.skinName = "BitrateProMini"
		else:
			cpos = (CFG.med_x.value, CFG.med_y.value)
			metrics = _medium_metrics(dw, dh, CFG.osd_position.value, overlay=True, custom_pos=cpos)
			self.skin = build_medium_skin(dw, dh, CFG.osd_position.value, CFG.transparency.value, overlay=True, custom_pos=cpos)
			self.skinName = "BitrateProMedium"

		Screen.__init__(self, session)
		self._bounds.update({"x": metrics["x"], "y": metrics["y"], "w": metrics["win_w"], "h": metrics["win_h"]})
		self._init_preview_widgets()

		self["posActions"] = ActionMap(
			["OkCancelActions", "ColorActions", "DirectionActions", "NumberActions"],
			{
				"up": lambda: self._nudge(0, -15),
				"down": lambda: self._nudge(0, 15),
				"left": lambda: self._nudge(-15, 0),
				"right": lambda: self._nudge(15, 0),
				"2": lambda: self._nudge(0, -60),
				"8": lambda: self._nudge(0, 60),
				"4": lambda: self._nudge(-60, 0),
				"6": lambda: self._nudge(60, 0),
				"ok": self._save,
				"green": self._save,
				"yellow": self._reset_corner,
				"cancel": self.close,
				"red": self.close,
			},
			-2,
		)
		self.onLayoutFinish.append(self._update_coords_label)

	def _init_preview_widgets(self):
		self["video_bar"] = ProgressBar()
		self["video_bar"].setValue(35)
		if self._mode == "compact":
			self["mini_v_lbl"] = Label("Video")
			self["mini_v_val"] = Label("3214 kbit/s")
			self["mini_a_lbl"] = Label("Audio")
			self["mini_a_val"] = Label("193 kbit/s")
			self["mini_t_lbl"] = Label("Pozicija")
			self["mini_t_val"] = Label("")
		else:
			self["ch_name"] = Label("")
			self["stream_info"] = Label("OK: sačuvaj")
			is_sr = CFG.ui_lang.value == "sr"
			self["mh_lbl"] = Label("Tok" if is_sr else "Stream")
			self["mh_cur"] = Label("Tren" if is_sr else "Cur")
			self["mh_min"] = Label("Min")
			self["mh_max"] = Label("Maks" if is_sr else "Max")
			self["mh_avg"] = Label("Pros" if is_sr else "Avg")
			for pref, vals in (("mv", ("Video", "3214", "2906", "3650", "3280")), ("ma", ("Audio", "193", "191", "196", "194"))):
				self[f"{pref}_lbl"] = Label(vals[0])
				self[f"{pref}_cur"] = Label(vals[1])
				self[f"{pref}_min"] = Label(vals[2])
				self[f"{pref}_max"] = Label(vals[3])
				self[f"{pref}_avg"] = Label(vals[4])
			self["total_live"] = Label("[OK] Sačuvaj  •  [ŽUTO] Reset  •  [EXIT] Otkaži")
			for i in range(16):
				self[f"mbar_{i}"] = Label("")

	def _update_coords_label(self):
		txt = f"X:{self._bounds['x']}  Y:{self._bounds['y']}"
		if self._mode == "compact":
			self["mini_t_val"].setText(f"{txt}  (OK)")
		else:
			self["ch_name"].setText(txt)

	def _nudge(self, dx, dy):
		b = self._bounds
		b["x"] = max(0, min(b["dw"] - b["w"], b["x"] + dx))
		b["y"] = max(0, min(b["dh"] - b["h"], b["y"] + dy))
		if self.instance is not None:
			self.instance.move(ePoint(b["x"], b["y"]))
		self._update_coords_label()

	def _reset_corner(self):
		b = self._bounds
		if self._mode == "compact":
			m = _mini_metrics(b["dw"], b["dh"], CFG.osd_position.value, overlay=True, custom_pos=None)
			CFG.mini_x.value = -1
			CFG.mini_y.value = -1
			CFG.mini_x.save()
			CFG.mini_y.save()
		else:
			m = _medium_metrics(b["dw"], b["dh"], CFG.osd_position.value, overlay=True, custom_pos=None)
			CFG.med_x.value = -1
			CFG.med_y.value = -1
			CFG.med_x.save()
			CFG.med_y.save()
		configfile.save()
		b["x"], b["y"] = m["x"], m["y"]
		if self.instance is not None:
			self.instance.move(ePoint(m["x"], m["y"]))
		self._update_coords_label()

	def _save(self):
		if self._mode == "compact":
			CFG.mini_x.value = self._bounds["x"]
			CFG.mini_y.value = self._bounds["y"]
			CFG.mini_x.save()
			CFG.mini_y.save()
		else:
			CFG.med_x.value = self._bounds["x"]
			CFG.med_y.value = self._bounds["y"]
			CFG.med_x.save()
			CFG.med_y.save()
		configfile.save()
		self.close(True)

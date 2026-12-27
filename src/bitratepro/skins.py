BG_COLORS = {
	"solid": ("#0511161f", "#05192230", "#050d131b"),
	"semi": ("#2211161f", "#24192230", "#180d131b"),
	"glass": ("#4811161f", "#48192230", "#380d131b"),
}

THEMES = {
	"cyan": ("#0000d4ff", "#00ffd166", "#002ecc71", "#0080ed99"),
	"green": ("#002ecc71", "#00a3f7b5", "#0000d4ff", "#0080ed99"),
	"amber": ("#00ffaa00", "#00ffd166", "#00ff7f50", "#00ffe082"),
	"white": ("#00e0e6ed", "#00b0bec5", "#00cfd8dc", "#00ffffff"),
}

FONT_SCALES = {
	"normal": 1.0,
	"large": 1.12,
	"xlarge": 1.24,
}


def _resolve_palette(transparency):
	return BG_COLORS.get(transparency, BG_COLORS["semi"])


def _active_theme_name():
	try:
		from .i18n import CFG
		return CFG.theme.value
	except Exception:
		return "cyan"


def _active_font_scale():
	try:
		from .i18n import CFG
		return FONT_SCALES.get(CFG.font_scale.value, 1.0)
	except Exception:
		return 1.0


def get_theme_colors(theme_name=None):
	name = theme_name or _active_theme_name()
	return THEMES.get(name, THEMES["cyan"])


def _apply_theme(xml, theme_name=None):
	name = theme_name or _active_theme_name()
	if name == "cyan" or name not in THEMES:
		return xml
	accent, audio, total, total_txt = THEMES[name]
	return (
		xml.replace("#0000d4ff", accent)
		.replace("#00ffd166", audio)
		.replace("#002ecc71", total)
		.replace("#0080ed99", total_txt)
	)


def build_dashboard_skin(desktop_w, transparency="semi"):
	bg_main, bg_card, bg_hdr = _resolve_palette(transparency)
	if desktop_w >= 1920:
		return _apply_theme(f"""
		<screen name="BitrateProDashboard" position="center,center" size="1480,840" title="BitratePro" zPosition="100" flags="wfNoBorder" backgroundColor="{bg_main}">
			<eLabel position="0,0" size="1480,74" backgroundColor="{bg_hdr}" zPosition="-1" />
			<eLabel position="0,72" size="1480,3" backgroundColor="#0000d4ff" zPosition="1" />
			<widget name="app_title" position="34,14" size="640,46" font="Regular;34" foregroundColor="#00ffffff" backgroundColor="{bg_hdr}" transparent="1" valign="center" zPosition="2" />
			<widget name="engine_badge" position="690,18" size="330,38" font="Regular;22" foregroundColor="#0000e676" backgroundColor="{bg_hdr}" transparent="1" halign="center" valign="center" zPosition="2" />
			<widget name="top_hint" position="1030,18" size="416,38" font="Regular;21" foregroundColor="#00a8b8cc" backgroundColor="{bg_hdr}" transparent="1" halign="right" valign="center" zPosition="2" />

			<eLabel position="30,96" size="520,646" backgroundColor="{bg_card}" zPosition="0" />
			<widget name="picon" position="205,104" size="170,94" alphatest="blend" scale="1" transparent="1" zPosition="2" />
			<widget name="ch_name" position="50,202" size="480,34" font="Regular;26" foregroundColor="#00ffffff" backgroundColor="{bg_card}" transparent="1" halign="center" valign="center" noWrap="1" zPosition="2" />
			<widget name="ch_provider" position="50,236" size="480,24" font="Regular;18" foregroundColor="#0000d4ff" backgroundColor="{bg_card}" transparent="1" halign="center" valign="center" noWrap="1" zPosition="2" />
			<eLabel position="54,264" size="472,2" backgroundColor="#002b394d" zPosition="1" />

			<widget name="stream_info" position="54,270" size="472,28" font="Regular;20" foregroundColor="#00ffd166" backgroundColor="{bg_card}" transparent="1" halign="center" valign="center" noWrap="1" zPosition="2" />
			<widget name="ch_pids" position="48,302" size="484,258" font="Regular;18" foregroundColor="#00c8d4e3" backgroundColor="{bg_card}" transparent="1" halign="center" valign="top" zPosition="2" />
			<eLabel position="54,564" size="472,2" backgroundColor="#002b394d" zPosition="1" />

			<widget name="snr_label" position="54,572" size="472,24" font="Regular;19" foregroundColor="#00e0e8f0" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="snr_bar" position="54,598" size="472,12" backgroundColor="#00263244" foregroundColor="#002ecc71" borderWidth="1" borderColor="#003a4c66" zPosition="2" />
			<widget name="agc_label" position="54,618" size="472,24" font="Regular;19" foregroundColor="#00e0e8f0" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="agc_bar" position="54,644" size="472,12" backgroundColor="#00263244" foregroundColor="#003498db" borderWidth="1" borderColor="#003a4c66" zPosition="2" />
			<widget name="ca_badge" position="54,668" size="472,54" font="Regular;20" foregroundColor="#0080ed99" backgroundColor="{bg_card}" transparent="1" halign="center" valign="center" zPosition="2" />

			<eLabel position="574,96" size="876,204" backgroundColor="{bg_card}" zPosition="0" />
			<eLabel position="574,96" size="6,204" backgroundColor="#0000d4ff" zPosition="1" />
			<widget name="video_caption" position="602,110" size="300,38" font="Regular;26" foregroundColor="#0000d4ff" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="video_live" position="910,106" size="514,46" font="Regular;34" foregroundColor="#00ffffff" backgroundColor="{bg_card}" transparent="1" halign="right" zPosition="2" />
			<widget name="video_bar" position="602,168" size="822,22" backgroundColor="#00263244" foregroundColor="#0000d4ff" borderWidth="1" borderColor="#003a4c66" zPosition="2" />
			<widget name="video_stats" position="602,212" size="822,70" font="Regular;24" foregroundColor="#00d0dce8" backgroundColor="{bg_card}" transparent="1" zPosition="2" />

			<eLabel position="574,318" size="876,196" backgroundColor="{bg_card}" zPosition="0" />
			<eLabel position="574,318" size="6,196" backgroundColor="#00ffd166" zPosition="1" />
			<widget name="audio_caption" position="602,332" size="300,38" font="Regular;26" foregroundColor="#00ffd166" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="audio_live" position="910,328" size="514,46" font="Regular;34" foregroundColor="#00ffffff" backgroundColor="{bg_card}" transparent="1" halign="right" zPosition="2" />
			<widget name="audio_bar" position="602,388" size="822,20" backgroundColor="#00263244" foregroundColor="#00ffd166" borderWidth="1" borderColor="#003a4c66" zPosition="2" />
			<widget name="audio_stats" position="602,430" size="822,68" font="Regular;24" foregroundColor="#00d0dce8" backgroundColor="{bg_card}" transparent="1" zPosition="2" />

			<eLabel position="574,532" size="876,210" backgroundColor="{bg_card}" zPosition="0" />
			<eLabel position="574,532" size="6,210" backgroundColor="#002ecc71" zPosition="1" />
			<widget name="total_caption" position="602,548" size="310,38" font="Regular;26" foregroundColor="#002ecc71" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="total_live" position="910,544" size="514,44" font="Regular;32" foregroundColor="#0080ed99" backgroundColor="{bg_card}" transparent="1" halign="right" zPosition="2" />
			<widget name="session_stats" position="602,604" size="822,40" font="Regular;23" foregroundColor="#00dce6f2" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="history_label" position="602,646" size="360,28" font="Regular;20" foregroundColor="#0098b4d4" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<eLabel position="602,696" size="360,2" backgroundColor="#002b394d" zPosition="2" />
			<widget name="hbar_0" position="604,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_1" position="622,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_2" position="640,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_3" position="658,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_4" position="676,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_5" position="694,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_6" position="712,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_7" position="730,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_8" position="748,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_9" position="766,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_10" position="784,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_11" position="802,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_12" position="820,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_13" position="838,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_14" position="856,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_15" position="874,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_16" position="892,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_17" position="910,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_18" position="928,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_19" position="946,694" size="14,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="history_text" position="602,704" size="822,30" font="Regular;20" foregroundColor="#0098b4d4" backgroundColor="{bg_card}" transparent="1" zPosition="2" />

			<eLabel position="30,758" size="1420,2" backgroundColor="#002b394d" zPosition="0" />
			<eLabel position="30,774" size="334,50" backgroundColor="#00e74c3c" zPosition="0" />
			<widget name="key_red" position="30,774" size="334,50" font="Regular;24" foregroundColor="#00ffffff" backgroundColor="#00e74c3c" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="392,774" size="334,50" backgroundColor="#0027ae60" zPosition="0" />
			<widget name="key_green" position="392,774" size="334,50" font="Regular;24" foregroundColor="#00ffffff" backgroundColor="#0027ae60" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="754,774" size="334,50" backgroundColor="#00f39c12" zPosition="0" />
			<widget name="key_yellow" position="754,774" size="334,50" font="Regular;24" foregroundColor="#000000" backgroundColor="#00f39c12" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="1116,774" size="334,50" backgroundColor="#002980b9" zPosition="0" />
			<widget name="key_blue" position="1116,774" size="334,50" font="Regular;24" foregroundColor="#00ffffff" backgroundColor="#002980b9" transparent="1" halign="center" valign="center" zPosition="2" />
		</screen>""")
	return _apply_theme(f"""
		<screen name="BitrateProDashboard" position="center,center" size="1060,620" title="BitratePro" zPosition="100" flags="wfNoBorder" backgroundColor="{bg_main}">
			<eLabel position="0,0" size="1060,54" backgroundColor="{bg_hdr}" zPosition="-1" />
			<eLabel position="0,52" size="1060,2" backgroundColor="#0000d4ff" zPosition="1" />
			<widget name="app_title" position="22,8" size="460,36" font="Regular;24" foregroundColor="#00ffffff" backgroundColor="{bg_hdr}" transparent="1" valign="center" zPosition="2" />
			<widget name="engine_badge" position="490,12" size="250,28" font="Regular;17" foregroundColor="#0000e676" backgroundColor="{bg_hdr}" transparent="1" halign="center" valign="center" zPosition="2" />
			<widget name="top_hint" position="750,12" size="288,28" font="Regular;16" foregroundColor="#00a8b8cc" backgroundColor="{bg_hdr}" transparent="1" halign="right" valign="center" zPosition="2" />

			<eLabel position="20,68" size="370,478" backgroundColor="{bg_card}" zPosition="0" />
			<widget name="picon" position="140,72" size="130,72" alphatest="blend" scale="1" transparent="1" zPosition="2" />
			<widget name="ch_name" position="32,148" size="346,24" font="Regular;19" foregroundColor="#00ffffff" backgroundColor="{bg_card}" transparent="1" halign="center" noWrap="1" zPosition="2" />
			<widget name="ch_provider" position="32,172" size="346,18" font="Regular;14" foregroundColor="#0000d4ff" backgroundColor="{bg_card}" transparent="1" halign="center" noWrap="1" zPosition="2" />
			<widget name="stream_info" position="32,192" size="346,20" font="Regular;15" foregroundColor="#00ffd166" backgroundColor="{bg_card}" transparent="1" halign="center" noWrap="1" zPosition="2" />
			<widget name="ch_pids" position="28,216" size="354,190" font="Regular;13" foregroundColor="#00c8d4e3" backgroundColor="{bg_card}" transparent="1" halign="center" valign="top" zPosition="2" />
			<widget name="snr_label" position="36,412" size="338,18" font="Regular;14" foregroundColor="#00e0e8f0" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="snr_bar" position="36,432" size="338,10" backgroundColor="#00263244" foregroundColor="#002ecc71" zPosition="2" />
			<widget name="agc_label" position="36,448" size="338,18" font="Regular;14" foregroundColor="#00e0e8f0" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="agc_bar" position="36,468" size="338,10" backgroundColor="#00263244" foregroundColor="#003498db" zPosition="2" />
			<widget name="ca_badge" position="36,488" size="338,44" font="Regular;14" foregroundColor="#0080ed99" backgroundColor="{bg_card}" transparent="1" halign="center" valign="center" zPosition="2" />

			<eLabel position="408,68" size="632,150" backgroundColor="{bg_card}" zPosition="0" />
			<widget name="video_caption" position="426,78" size="210,28" font="Regular;19" foregroundColor="#0000d4ff" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="video_live" position="640,76" size="382,32" font="Regular;23" foregroundColor="#00ffffff" backgroundColor="{bg_card}" transparent="1" halign="right" zPosition="2" />
			<widget name="video_bar" position="426,118" size="596,16" backgroundColor="#00263244" foregroundColor="#0000d4ff" zPosition="2" />
			<widget name="video_stats" position="426,148" size="596,56" font="Regular;17" foregroundColor="#00d0dce8" backgroundColor="{bg_card}" transparent="1" zPosition="2" />

			<eLabel position="408,230" size="632,150" backgroundColor="{bg_card}" zPosition="0" />
			<widget name="audio_caption" position="426,240" size="210,28" font="Regular;19" foregroundColor="#00ffd166" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="audio_live" position="640,238" size="382,32" font="Regular;23" foregroundColor="#00ffffff" backgroundColor="{bg_card}" transparent="1" halign="right" zPosition="2" />
			<widget name="audio_bar" position="426,280" size="596,16" backgroundColor="#00263244" foregroundColor="#00ffd166" zPosition="2" />
			<widget name="audio_stats" position="426,310" size="596,56" font="Regular;17" foregroundColor="#00d0dce8" backgroundColor="{bg_card}" transparent="1" zPosition="2" />

			<eLabel position="408,392" size="632,154" backgroundColor="{bg_card}" zPosition="0" />
			<widget name="total_caption" position="426,404" size="220,28" font="Regular;19" foregroundColor="#002ecc71" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="total_live" position="640,402" size="382,32" font="Regular;22" foregroundColor="#0080ed99" backgroundColor="{bg_card}" transparent="1" halign="right" zPosition="2" />
			<widget name="session_stats" position="426,446" size="596,30" font="Regular;16" foregroundColor="#00dce6f2" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<widget name="history_label" position="426,476" size="260,20" font="Regular;14" foregroundColor="#0098b4d4" backgroundColor="{bg_card}" transparent="1" zPosition="2" />
			<eLabel position="426,520" size="260,1" backgroundColor="#002b394d" zPosition="2" />
			<widget name="hbar_0" position="428,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_1" position="441,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_2" position="454,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_3" position="467,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_4" position="480,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_5" position="493,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_6" position="506,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_7" position="519,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_8" position="532,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_9" position="545,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_10" position="558,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_11" position="571,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_12" position="584,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_13" position="597,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_14" position="610,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_15" position="623,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_16" position="636,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_17" position="649,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_18" position="662,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="hbar_19" position="675,518" size="10,2" backgroundColor="#0000d4ff" zPosition="3" />
			<widget name="history_text" position="426,523" size="596,20" font="Regular;14" foregroundColor="#0098b4d4" backgroundColor="{bg_card}" transparent="1" zPosition="2" />

			<eLabel position="20,566" size="240,38" backgroundColor="#00e74c3c" zPosition="0" />
			<widget name="key_red" position="20,566" size="240,38" font="Regular;18" foregroundColor="#00ffffff" backgroundColor="#00e74c3c" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="280,566" size="240,38" backgroundColor="#0027ae60" zPosition="0" />
			<widget name="key_green" position="280,566" size="240,38" font="Regular;18" foregroundColor="#00ffffff" backgroundColor="#0027ae60" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="540,566" size="240,38" backgroundColor="#00f39c12" zPosition="0" />
			<widget name="key_yellow" position="540,566" size="240,38" font="Regular;18" foregroundColor="#000000" backgroundColor="#00f39c12" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="800,566" size="240,38" backgroundColor="#002980b9" zPosition="0" />
			<widget name="key_blue" position="800,566" size="240,38" font="Regular;18" foregroundColor="#00ffffff" backgroundColor="#002980b9" transparent="1" halign="center" valign="center" zPosition="2" />
		</screen>""")


def _resolve_xy(custom_pos, default_x, default_y, desktop_w, desktop_h, win_w, win_h):
	if custom_pos and custom_pos[0] >= 0 and custom_pos[1] >= 0:
		cx = max(0, min(desktop_w - win_w, int(custom_pos[0])))
		cy = max(0, min(desktop_h - win_h, int(custom_pos[1])))
		return cx, cy
	return default_x, default_y


def _mini_metrics(desktop_w, desktop_h, position, overlay=False, custom_pos=None):
	fs = _active_font_scale()
	sx = max(0.65, desktop_w / 1920.0)
	sy = max(0.65, desktop_h / 1080.0)

	def px(val):
		return int(round(val * sx))

	def py(val):
		return int(round(val * sy))

	win_w = px(340)
	win_h = py(136 if overlay else 172)
	mx = px(96 if overlay else 42)
	top_y = py(192 if overlay else 42)
	bot_y = max(10, desktop_h - win_h - py(300 if overlay else 42))
	pad = px(14)
	in_w = win_w - 2 * pad
	gap = px(6)
	btn_w = (in_w - 3 * gap) // 4
	def_x = mx if "left" in position else max(10, desktop_w - win_w - mx)
	def_y = top_y if "top" in position else bot_y
	pos_x, pos_y = _resolve_xy(custom_pos, def_x, def_y, desktop_w, desktop_h, win_w, win_h)
	return {
		"x": pos_x,
		"y": pos_y,
		"win_w": win_w,
		"win_h": win_h,
		"pad": pad,
		"in_w": in_w,
		"lbl_w": px(96),
		"val_x": pad + px(96),
		"val_w": in_w - px(96),
		"f_v_lbl": max(14, py(20 * fs)),
		"f_v_val": max(19, py(29 * fs)),
		"f_a_lbl": max(13, py(18 * fs)),
		"f_a_val": max(17, py(26 * fs)),
		"f_tot": max(13, py(18 * fs)),
		"f_btn": max(11, py(14)),
		"y_v": py(10),
		"h_v": py(36),
		"y_v_lbl": py(16),
		"y_bar": py(50),
		"bar_h": max(4, py(5)),
		"y_a": py(62),
		"h_a": py(32),
		"y_a_lbl": py(66),
		"y_t": py(98),
		"h_t": py(26),
		"y_sep": py(132),
		"y_btn_line": py(137),
		"y_btn": py(142),
		"h_btn": py(24),
		"btn_w": btn_w,
		"b2": pad + btn_w + gap,
		"b3": pad + 2 * (btn_w + gap),
		"b4": pad + 3 * (btn_w + gap),
	}


def build_mini_skin(desktop_w, desktop_h, position="top_right", transparency="semi", overlay=False, custom_pos=None):
	bg_main, _, _ = _resolve_palette(transparency)
	m = _mini_metrics(desktop_w, desktop_h, position, overlay=overlay, custom_pos=custom_pos)
	m["bg_main"] = bg_main
	footer = ""
	if not overlay:
		footer = (
			'<eLabel position="{pad},{y_sep}" size="{in_w},1" backgroundColor="#002b394d" zPosition="1" />'
			'<eLabel position="{pad},{y_btn_line}" size="{btn_w},3" backgroundColor="#00e74c3c" zPosition="2" />'
			'<widget name="key_red" position="{pad},{y_btn}" size="{btn_w},{h_btn}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
			'<eLabel position="{b2},{y_btn_line}" size="{btn_w},3" backgroundColor="#0027ae60" zPosition="2" />'
			'<widget name="key_green" position="{b2},{y_btn}" size="{btn_w},{h_btn}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
			'<eLabel position="{b3},{y_btn_line}" size="{btn_w},3" backgroundColor="#00f39c12" zPosition="2" />'
			'<widget name="key_yellow" position="{b3},{y_btn}" size="{btn_w},{h_btn}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
			'<eLabel position="{b4},{y_btn_line}" size="{btn_w},3" backgroundColor="#002980b9" zPosition="2" />'
			'<widget name="key_blue" position="{b4},{y_btn}" size="{btn_w},{h_btn}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
		)
	return _apply_theme((
		'<screen name="BitrateProMini" position="{x},{y}" size="{win_w},{win_h}" '
		'title="BitratePro Mini" zPosition="100" flags="wfNoBorder" backgroundColor="{bg_main}">'
		'<eLabel position="0,0" size="{win_w},3" backgroundColor="#0000d4ff" zPosition="2" />'
		'<widget name="mini_v_lbl" position="{pad},{y_v_lbl}" size="{lbl_w},{h_v}" font="Regular;{f_v_lbl}" foregroundColor="#0000d4ff" transparent="1" valign="top" noWrap="1" zPosition="2" />'
		'<widget name="mini_v_val" position="{val_x},{y_v}" size="{val_w},{h_v}" font="Regular;{f_v_val}" foregroundColor="#00ffffff" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="video_bar" position="{pad},{y_bar}" size="{in_w},{bar_h}" backgroundColor="#00263244" foregroundColor="#0000d4ff" zPosition="2" />'
		'<widget name="mini_a_lbl" position="{pad},{y_a_lbl}" size="{lbl_w},{h_a}" font="Regular;{f_a_lbl}" foregroundColor="#00ffd166" transparent="1" valign="top" noWrap="1" zPosition="2" />'
		'<widget name="mini_a_val" position="{val_x},{y_a}" size="{val_w},{h_a}" font="Regular;{f_a_val}" foregroundColor="#00ffffff" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mini_t_lbl" position="{pad},{y_t}" size="{lbl_w},{h_t}" font="Regular;{f_tot}" foregroundColor="#0080ed99" transparent="1" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mini_t_val" position="{val_x},{y_t}" size="{val_w},{h_t}" font="Regular;{f_tot}" foregroundColor="#0080ed99" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		+ footer
		+ "</screen>"
	).format(**m))


def _medium_metrics(desktop_w, desktop_h, position, overlay=False, custom_pos=None):
	fs = _active_font_scale()
	scale = max(0.65, desktop_w / 1920.0)

	def sp(val):
		return int(round(val * scale))

	win_w = sp(500)
	win_h = sp(292 if overlay else 346)
	pad = sp(16)
	in_w = win_w - 2 * pad
	gap = sp(6)
	btn_w = (in_w - 3 * gap) // 4
	hdr_h = sp(48)
	mx = sp(96 if overlay else 42)
	top_y = sp(192 if overlay else 42)
	bot_y = max(10, desktop_h - win_h - sp(300 if overlay else 42))
	def_x = mx if "left" in position else max(10, desktop_w - win_w - mx)
	def_y = top_y if "top" in position else bot_y
	pos_x, pos_y = _resolve_xy(custom_pos, def_x, def_y, desktop_w, desktop_h, win_w, win_h)
	return {
		"x": pos_x,
		"y": pos_y,
		"win_w": win_w,
		"win_h": win_h,
		"pad": pad,
		"in_w": in_w,
		"half_w": int(in_w * 0.44),
		"right_w": in_w - int(in_w * 0.44),
		"half_x": pad + int(in_w * 0.44),
		"c0_x": pad,
		"c0_w": sp(88),
		"c1_x": pad + sp(88),
		"c2_x": pad + sp(88) + (in_w - sp(88)) // 4,
		"c3_x": pad + sp(88) + 2 * ((in_w - sp(88)) // 4),
		"c4_x": pad + sp(88) + 3 * ((in_w - sp(88)) // 4),
		"cw": (in_w - sp(88)) // 4,
		"hdr_h": hdr_h,
		"hdr_th": hdr_h - 6,
		"f_hdr": max(17, sp(25 * fs)),
		"f_md": max(17, sp(25 * fs)),
		"f_sm": max(14, sp(18 * fs)),
		"f_btn": max(13, sp(16)),
		"y1": hdr_h + sp(12),
		"y2": hdr_h + sp(46),
		"y3": hdr_h + sp(88),
		"y4": hdr_h + sp(132),
		"y_spk": hdr_h + sp(174),
		"spk_h": sp(22),
		"y5": hdr_h + sp(204),
		"y6": win_h - sp(36),
		"yb": win_h - sp(40),
		"rh_sm": sp(30),
		"rh_md": sp(38),
		"bar_h": max(6, sp(10)),
		"btn_w": btn_w,
		"b2": pad + btn_w + gap,
		"b3": pad + 2 * (btn_w + gap),
		"b4": pad + 3 * (btn_w + gap),
	}


def build_medium_skin(desktop_w, desktop_h, position="top_right", transparency="semi", overlay=False, custom_pos=None):
	bg_main, _, bg_hdr = _resolve_palette(transparency)
	m = _medium_metrics(desktop_w, desktop_h, position, overlay=overlay, custom_pos=custom_pos)
	m["bg_main"] = bg_main
	m["bg_hdr"] = bg_hdr
	footer = ""
	if not overlay:
		footer = (
			'<eLabel position="{pad},{yb}" size="{btn_w},3" backgroundColor="#00e74c3c" zPosition="2" />'
			'<widget name="key_red" position="{pad},{y6}" size="{btn_w},{rh_sm}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
			'<eLabel position="{b2},{yb}" size="{btn_w},3" backgroundColor="#0027ae60" zPosition="2" />'
			'<widget name="key_green" position="{b2},{y6}" size="{btn_w},{rh_sm}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
			'<eLabel position="{b3},{yb}" size="{btn_w},3" backgroundColor="#00f39c12" zPosition="2" />'
			'<widget name="key_yellow" position="{b3},{y6}" size="{btn_w},{rh_sm}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
			'<eLabel position="{b4},{yb}" size="{btn_w},3" backgroundColor="#002980b9" zPosition="2" />'
			'<widget name="key_blue" position="{b4},{y6}" size="{btn_w},{rh_sm}" font="Regular;{f_btn}" foregroundColor="#00dce6f2" transparent="1" halign="center" zPosition="2" />'
		)
	spk_gap = max(2, int(round(m["in_w"] / 16.0)))
	spk_w = max(4, spk_gap - 3)
	spk_parts = []
	for i in range(16):
		sx_pos = m["pad"] + i * spk_gap
		spk_parts.append(
			f'<widget name="mbar_{i}" position="{sx_pos},{{y_spk}}" size="{spk_w},2" backgroundColor="#0000d4ff" zPosition="3" />'
		)
	sparkline = "".join(spk_parts)
	return _apply_theme((
		'<screen name="BitrateProMedium" position="{x},{y}" size="{win_w},{win_h}" '
		'title="BitratePro Medium" zPosition="100" flags="wfNoBorder" backgroundColor="{bg_main}">'
		'<eLabel position="0,0" size="{win_w},{hdr_h}" backgroundColor="{bg_hdr}" zPosition="-1" />'
		'<eLabel position="0,{hdr_h}" size="{win_w},2" backgroundColor="#0000d4ff" zPosition="1" />'
		'<widget name="ch_name" position="{pad},4" size="{half_w},{hdr_th}" font="Regular;{f_hdr}" '
		'foregroundColor="#00ffffff" backgroundColor="{bg_hdr}" transparent="1" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="stream_info" position="{half_x},4" size="{right_w},{hdr_th}" font="Regular;{f_sm}" '
		'foregroundColor="#00ffd166" backgroundColor="{bg_hdr}" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mh_lbl" position="{c0_x},{y1}" size="{c0_w},{rh_sm}" font="Regular;{f_sm}" foregroundColor="#0090a4bc" transparent="1" halign="left" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mh_cur" position="{c1_x},{y1}" size="{cw},{rh_sm}" font="Regular;{f_sm}" foregroundColor="#0090a4bc" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mh_min" position="{c2_x},{y1}" size="{cw},{rh_sm}" font="Regular;{f_sm}" foregroundColor="#0090a4bc" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mh_max" position="{c3_x},{y1}" size="{cw},{rh_sm}" font="Regular;{f_sm}" foregroundColor="#0090a4bc" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mh_avg" position="{c4_x},{y1}" size="{cw},{rh_sm}" font="Regular;{f_sm}" foregroundColor="#0090a4bc" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mv_lbl" position="{c0_x},{y2}" size="{c0_w},{rh_md}" font="Regular;{f_md}" foregroundColor="#0000d4ff" transparent="1" halign="left" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mv_cur" position="{c1_x},{y2}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#0000d4ff" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mv_min" position="{c2_x},{y2}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#0000d4ff" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mv_max" position="{c3_x},{y2}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#0000d4ff" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="mv_avg" position="{c4_x},{y2}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#0000d4ff" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="ma_lbl" position="{c0_x},{y3}" size="{c0_w},{rh_md}" font="Regular;{f_md}" foregroundColor="#00ffd166" transparent="1" halign="left" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="ma_cur" position="{c1_x},{y3}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#00ffd166" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="ma_min" position="{c2_x},{y3}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#00ffd166" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="ma_max" position="{c3_x},{y3}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#00ffd166" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="ma_avg" position="{c4_x},{y3}" size="{cw},{rh_md}" font="Regular;{f_md}" foregroundColor="#00ffd166" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />'
		'<widget name="total_live" position="{pad},{y4}" size="{in_w},{rh_md}" font="Regular;{f_md}" foregroundColor="#0080ed99" transparent="1" zPosition="2" />'
		+ sparkline
		+ '<widget name="video_bar" position="{pad},{y5}" size="{in_w},{bar_h}" backgroundColor="#00263244" foregroundColor="#0000d4ff" zPosition="2" />'
		+ footer
		+ "</screen>"
	).format(**m))


def build_setup_skin(desktop_w):
	if desktop_w >= 1920:
		return _apply_theme("""
		<screen name="BitrateProSetup" position="center,center" size="1180,768" title="BitratePro - Podešavanja" flags="wfNoBorder" backgroundColor="#1211161f">
			<eLabel position="0,0" size="1180,72" backgroundColor="#080d131b" zPosition="-1" />
			<eLabel position="0,70" size="1180,3" backgroundColor="#0000d4ff" zPosition="1" />
			<widget name="title_label" position="34,14" size="1112,44" font="Regular;32" foregroundColor="#00ffffff" backgroundColor="#080d131b" transparent="1" valign="center" zPosition="2" />

			<eLabel position="30,94" size="1120,464" backgroundColor="#18192230" zPosition="0" />
			<widget name="config" position="48,110" size="1084,432" itemHeight="48" font="Regular;26" scrollbarMode="showOnDemand" backgroundColor="#18192230" foregroundColor="#00ffffff" backgroundColorSelected="#00263a54" foregroundColorSelected="#0000d4ff" transparent="1" zPosition="2" />

			<eLabel position="30,574" size="1120,96" backgroundColor="#18192230" zPosition="0" />
			<widget name="description" position="48,586" size="1084,72" font="Regular;23" foregroundColor="#00ffd166" backgroundColor="#18192230" transparent="1" valign="center" halign="center" zPosition="2" />

			<eLabel position="30,694" size="262,50" backgroundColor="#00e74c3c" zPosition="0" />
			<widget name="key_red" position="30,694" size="262,50" font="Regular;24" foregroundColor="#00ffffff" backgroundColor="#00e74c3c" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="316,694" size="262,50" backgroundColor="#0027ae60" zPosition="0" />
			<widget name="key_green" position="316,694" size="262,50" font="Regular;24" foregroundColor="#00ffffff" backgroundColor="#0027ae60" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="602,694" size="262,50" backgroundColor="#00f39c12" zPosition="0" />
			<widget name="key_yellow" position="602,694" size="262,50" font="Regular;24" foregroundColor="#000000" backgroundColor="#00f39c12" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="888,694" size="262,50" backgroundColor="#002980b9" zPosition="0" />
			<widget name="key_blue" position="888,694" size="262,50" font="Regular;24" foregroundColor="#00ffffff" backgroundColor="#002980b9" transparent="1" halign="center" valign="center" zPosition="2" />
		</screen>""")
	return _apply_theme("""
		<screen name="BitrateProSetup" position="center,center" size="860,540" title="BitratePro - Podešavanja" flags="wfNoBorder" backgroundColor="#1211161f">
			<eLabel position="0,0" size="860,52" backgroundColor="#080d131b" zPosition="-1" />
			<eLabel position="0,50" size="860,2" backgroundColor="#0000d4ff" zPosition="1" />
			<widget name="title_label" position="24,10" size="812,32" font="Regular;22" foregroundColor="#00ffffff" backgroundColor="#080d131b" transparent="1" valign="center" zPosition="2" />

			<eLabel position="22,66" size="816,320" backgroundColor="#18192230" zPosition="0" />
			<widget name="config" position="34,76" size="792,300" itemHeight="36" font="Regular;19" scrollbarMode="showOnDemand" backgroundColor="#18192230" foregroundColor="#00ffffff" backgroundColorSelected="#00263a54" foregroundColorSelected="#0000d4ff" transparent="1" zPosition="2" />

			<eLabel position="22,398" size="816,68" backgroundColor="#18192230" zPosition="0" />
			<widget name="description" position="34,406" size="792,52" font="Regular;17" foregroundColor="#00ffd166" backgroundColor="#18192230" transparent="1" valign="center" halign="center" zPosition="2" />

			<eLabel position="22,482" size="192,40" backgroundColor="#00e74c3c" zPosition="0" />
			<widget name="key_red" position="22,482" size="192,40" font="Regular;18" foregroundColor="#00ffffff" backgroundColor="#00e74c3c" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="230,482" size="192,40" backgroundColor="#0027ae60" zPosition="0" />
			<widget name="key_green" position="230,482" size="192,40" font="Regular;18" foregroundColor="#00ffffff" backgroundColor="#0027ae60" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="438,482" size="192,40" backgroundColor="#00f39c12" zPosition="0" />
			<widget name="key_yellow" position="438,482" size="192,40" font="Regular;18" foregroundColor="#000000" backgroundColor="#00f39c12" transparent="1" halign="center" valign="center" zPosition="2" />
			<eLabel position="646,482" size="192,40" backgroundColor="#002980b9" zPosition="0" />
			<widget name="key_blue" position="646,482" size="192,40" font="Regular;18" foregroundColor="#00ffffff" backgroundColor="#002980b9" transparent="1" halign="center" valign="center" zPosition="2" />
		</screen>""")


def build_ts_inspector_skin(desktop_w, transparency="semi"):
	bg_main, bg_card, bg_hdr = _resolve_palette(transparency)
	if desktop_w >= 1920:
		return _apply_theme(f"""
		<screen name="BitrateProTsInspector" position="center,center" size="980,580" title="BitratePro TS Inspector" zPosition="110" flags="wfNoBorder" backgroundColor="{bg_main}">
			<eLabel position="0,0" size="980,68" backgroundColor="{bg_hdr}" zPosition="-1" />
			<eLabel position="0,66" size="980,3" backgroundColor="#0000d4ff" zPosition="1" />
			<widget name="ts_title" position="30,12" size="640,44" font="Regular;30" foregroundColor="#00ffffff" backgroundColor="{bg_hdr}" transparent="1" valign="center" zPosition="2" />
			<widget name="ts_ch" position="660,16" size="290,36" font="Regular;22" foregroundColor="#00ffd166" backgroundColor="{bg_hdr}" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />
			<eLabel position="28,88" size="924,424" backgroundColor="{bg_card}" zPosition="0" />
			<widget name="ts_body" position="54,110" size="872,380" font="Regular;25" foregroundColor="#00dce6f2" backgroundColor="{bg_card}" transparent="1" valign="top" zPosition="2" />
			<widget name="ts_hint" position="28,526" size="924,38" font="Regular;22" foregroundColor="#0090a4bc" transparent="1" halign="center" valign="center" zPosition="2" />
		</screen>""")
	return _apply_theme(f"""
		<screen name="BitrateProTsInspector" position="center,center" size="700,420" title="BitratePro TS Inspector" zPosition="110" flags="wfNoBorder" backgroundColor="{bg_main}">
			<eLabel position="0,0" size="700,50" backgroundColor="{bg_hdr}" zPosition="-1" />
			<eLabel position="0,48" size="700,2" backgroundColor="#0000d4ff" zPosition="1" />
			<widget name="ts_title" position="20,8" size="460,34" font="Regular;21" foregroundColor="#00ffffff" backgroundColor="{bg_hdr}" transparent="1" valign="center" zPosition="2" />
			<widget name="ts_ch" position="470,10" size="210,30" font="Regular;16" foregroundColor="#00ffd166" backgroundColor="{bg_hdr}" transparent="1" halign="right" valign="center" noWrap="1" zPosition="2" />
			<eLabel position="18,64" size="664,308" backgroundColor="{bg_card}" zPosition="0" />
			<widget name="ts_body" position="36,78" size="628,280" font="Regular;18" foregroundColor="#00dce6f2" backgroundColor="{bg_card}" transparent="1" valign="top" zPosition="2" />
			<widget name="ts_hint" position="18,380" size="664,28" font="Regular;15" foregroundColor="#0090a4bc" transparent="1" halign="center" valign="center" zPosition="2" />
		</screen>""")

import glob
import os
from Components.config import ConfigInteger, ConfigSelection, ConfigSubsection, ConfigYesNo, config

from . import __author__, __version__

try:
	from Components.Renderer.Picon import getPiconName
except ImportError:
	getPiconName = None

VIDEO_CODECS = {
	0: "MPEG-2",
	1: "H.264 / AVC",
	2: "H.263",
	3: "VC-1",
	4: "MPEG-4",
	5: "VC-1 SM",
	6: "MPEG-1",
	7: "H.265 / HEVC",
	8: "VP8",
	9: "VP9",
	10: "Xvid",
	14: "AVS",
	21: "AV1",
}

CA_NAMES = {
	0x0100: "Seca",
	0x0500: "Viaccess",
	0x0600: "Irdeto",
	0x0900: "VideoGuard",
	0x0B00: "Conax",
	0x0D00: "Cryptoworks",
	0x1800: "Nagravision",
	0x2600: "BISS",
	0x4A00: "Bulcrypt",
}

TR = {
	"sr": {
		"title": f"BITRATE PRO v{__version__}  •  {__author__}",
		"top_hint": "[MENU] Meni  •  [PLAVO] Podešavanja",
		"exit": "Izlaz",
		"reset": "Reset statistike",
		"mini_osd": "Mini OSD",
		"med_view": "Srednji",
		"full_view": "Puni prikaz",
		"settings": "Podešavanja",
		"cancel": "Otkaži",
		"save": "Sačuvaj",
		"defaults": "Podrazumevano",
		"position": "Pozicija",
		"m_pos_mini": "Pomeri poziciju: Kompaktni Mini OSD",
		"m_pos_med": "Pomeri poziciju: Srednji (Tabela)",
		"video_cap": "VIDEO PROTOK",
		"audio_cap": "AUDIO PROTOK",
		"stream_cap": "MREŽNI STRIM (IPTV)",
		"total_cap": "UKUPAN PROTOK",
		"waiting": "Merenje u toku...",
		"no_service": "Nema aktivnog kanala",
		"stopped": "Servis zaustavljen",
		"fta": "Slobodan kanal (FTA)",
		"crypted": "Kodiran kanal",
		"min": "Min",
		"max": "Maks",
		"avg": "Prosek",
		"peak": "Vrh",
		"data": "Podaci",
		"time": "Vreme",
		"history": "Trend protoka (poslednjih 20 uzoraka)",
		"recent": "Poslednji (kbit/s)",
		"mini_hdr": "Tok       Tren      Min      Maks     Pros",
		"col_stream": "Tok",
		"col_cur": "Tren",
		"col_min": "Min",
		"col_max": "Maks",
		"col_avg": "Pros",
		"menu_title": f"BitratePro — Glavni Meni ({__author__})",
		"m_settings": "Podešavanja aplikacije",
		"m_toggle": "Prebaci prikaz (Puni / Srednji / Kompaktni)",
		"m_audio": "Audio trake (prikaz / promena)",
		"m_ts_info": "Napredni TS protok (TTX / Titlovi / PCR / TP)",
		"ts_title": "BitratePro — TS / Transponder Analiza",
		"ts_hint": "[OK / EXIT] Zatvori  •  [ZELENO] Reset",
		"m_diag": "Dijagnostika demux-a (sačuvaj log)",
		"m_csv": "CSV log: snimanje / status (/tmp/bitratepro_log.csv)",
		"m_reset": "Resetuj statistiku i brojače sesije",
		"m_export": "Sačuvaj izveštaj merenja (/tmp/bitratepro_report.txt)",
		"m_details": "Detaljne tehničke informacije o kanalu",
		"m_satfinder": "Otvori Signal Finder (Jačina signala)",
		"m_update": "Proveri ažuriranja (GitHub)",
		"m_about": "O aplikaciji (BitratePro)",
		"audio_title": "Izaberite audio traku",
		"audio_none": "Nema dostupnih audio traka na ovom kanalu.",
		"audio_switched": "Audio traka promenjena (PID %s).",
		"diag_saved": "Dijagnostika sačuvana u:\n/tmp/bitratepro_debug.log",
		"csv_on": "CSV log UKLJUČEN:\n/tmp/bitratepro_log.csv",
		"csv_off": "CSV log ISKLJUČEN.",
		"upd_latest": "Imate najnoviju verziju (v%s).",
		"upd_available": "Dostupna je nova verzija v%s (trenutna: v%s).\nŽelite li da je instalirate sada?",
		"upd_downloading": "Preuzimanje i instalacija BitratePro v%s...",
		"upd_done_restart": "BitratePro v%s je uspešno instaliran!\nRestartovati Enigma2 GUI sada?",
		"upd_err_net": "Greška pri povezivanju sa GitHub-om:\n",
		"upd_err_no_ipk": "Na GitHub Release-u nije pronađen .ipk paket.",
		"upd_err_install": "Greška pri instalaciji:\n",
		"saved_report": "Izveštaj je uspešno sačuvan u:\n/tmp/bitratepro_report.txt",
		"err_report": "Greška pri čuvanju izveštaja:\n",
		"no_satfinder": "Signal Finder modul nije pronađen na ovom imidžu.",
		"setup_title": f"BitratePro v{__version__} — Podešavanja ({__author__})",
	},
	"en": {
		"title": f"BITRATE PRO v{__version__}  •  {__author__}",
		"top_hint": "[MENU] Menu  •  [BLUE] Settings",
		"exit": "Exit",
		"reset": "Reset Stats",
		"mini_osd": "Mini OSD",
		"med_view": "Medium",
		"full_view": "Full View",
		"settings": "Settings",
		"cancel": "Cancel",
		"save": "Save",
		"defaults": "Defaults",
		"position": "Position",
		"m_pos_mini": "Move position: Compact Mini OSD",
		"m_pos_med": "Move position: Medium (Table)",
		"video_cap": "VIDEO BITRATE",
		"audio_cap": "AUDIO BITRATE",
		"stream_cap": "NETWORK STREAM (IPTV)",
		"total_cap": "TOTAL BITRATE",
		"waiting": "Measuring...",
		"no_service": "No active service",
		"stopped": "Service stopped",
		"fta": "Free To Air (FTA)",
		"crypted": "Encrypted",
		"min": "Min",
		"max": "Max",
		"avg": "Avg",
		"peak": "Peak",
		"data": "Data",
		"time": "Time",
		"history": "Bitrate trend (last 20 samples)",
		"recent": "Recent (kbit/s)",
		"mini_hdr": "Stream    Cur       Min      Max      Avg",
		"col_stream": "Stream",
		"col_cur": "Cur",
		"col_min": "Min",
		"col_max": "Max",
		"col_avg": "Avg",
		"menu_title": f"BitratePro — Main Menu ({__author__})",
		"m_settings": "Application Settings",
		"m_toggle": "Switch View (Full / Medium / Compact)",
		"m_audio": "Audio tracks (view / switch)",
		"m_ts_info": "Advanced TS bitrate (TTX / Subs / PCR / TP)",
		"ts_title": "BitratePro — TS / Transponder Inspector",
		"ts_hint": "[OK / EXIT] Close  •  [GREEN] Reset",
		"m_diag": "Demux diagnostics (save debug log)",
		"m_csv": "CSV log: toggle (/tmp/bitratepro_log.csv)",
		"m_reset": "Reset bitrate statistics and session counters",
		"m_export": "Export measurement report (/tmp/bitratepro_report.txt)",
		"m_details": "Detailed channel & PID technical info",
		"m_satfinder": "Open Signal Finder / Satfinder",
		"m_update": "Check for updates (GitHub)",
		"m_about": "About BitratePro",
		"audio_title": "Select audio track",
		"audio_none": "No audio tracks available on this service.",
		"audio_switched": "Audio track switched (PID %s).",
		"diag_saved": "Diagnostics saved to:\n/tmp/bitratepro_debug.log",
		"csv_on": "CSV logging ENABLED:\n/tmp/bitratepro_log.csv",
		"csv_off": "CSV logging DISABLED.",
		"upd_latest": "You already have the latest version (v%s).",
		"upd_available": "New version v%s is available (current: v%s).\nInstall now?",
		"upd_downloading": "Downloading and installing BitratePro v%s...",
		"upd_done_restart": "BitratePro v%s installed successfully!\nRestart Enigma2 GUI now?",
		"upd_err_net": "Failed to connect to GitHub:\n",
		"upd_err_no_ipk": "No .ipk asset found in the latest GitHub release.",
		"upd_err_install": "Installation failed:\n",
		"saved_report": "Report saved successfully to:\n/tmp/bitratepro_report.txt",
		"err_report": "Failed to save report:\n",
		"no_satfinder": "Signal Finder module is not available on this image.",
		"setup_title": f"BitratePro v{__version__} — Settings ({__author__})",
	},
	"de": {
		"title": f"BITRATE PRO v{__version__}  •  {__author__}",
		"top_hint": "[MENU] Menü  •  [BLAU] Einstellungen",
		"exit": "Beenden",
		"reset": "Reset",
		"mini_osd": "Mini OSD",
		"med_view": "Mittel",
		"full_view": "Vollbild",
		"settings": "Setup",
		"cancel": "Abbruch",
		"save": "Speichern",
		"defaults": "Standard",
		"position": "Position",
		"m_pos_mini": "Position verschieben: Kompaktes Mini OSD",
		"m_pos_med": "Position verschieben: Mittel (Tabelle)",
		"video_cap": "VIDEO-BITRATE",
		"audio_cap": "AUDIO-BITRATE",
		"stream_cap": "NETZWERK-STREAM (IPTV)",
		"total_cap": "GESAMT-BITRATE",
		"waiting": "Messung läuft...",
		"no_service": "Kein aktiver Sender",
		"stopped": "Sender gestoppt",
		"fta": "Frei empfangbar (FTA)",
		"crypted": "Verschlüsselt",
		"min": "Min",
		"max": "Max",
		"avg": "Ø",
		"peak": "Spitze",
		"data": "Daten",
		"time": "Zeit",
		"history": "Bitraten-Verlauf (letzte 20 Werte)",
		"recent": "Letzte (kbit/s)",
		"mini_hdr": "Stream    Akt       Min      Max      Ø",
		"col_stream": "Stream",
		"col_cur": "Akt",
		"col_min": "Min",
		"col_max": "Max",
		"col_avg": "Ø",
		"menu_title": f"BitratePro — Hauptmenü ({__author__})",
		"m_settings": "Einstellungen",
		"m_toggle": "Ansicht wechseln (Voll / Mittel / Kompakt)",
		"m_audio": "Audiospuren (anzeigen / wechseln)",
		"m_ts_info": "Erweiterte TS-Bitrate (TTX / UT / PCR / TP)",
		"ts_title": "BitratePro — TS / Transponder-Analyse",
		"ts_hint": "[OK / EXIT] Schließen  •  [GRÜN] Reset",
		"m_diag": "Demux-Diagnose (Log speichern)",
		"m_csv": "CSV-Log: umschalten (/tmp/bitratepro_log.csv)",
		"m_reset": "Statistik zurücksetzen",
		"m_export": "Bericht speichern (/tmp/bitratepro_report.txt)",
		"m_details": "Technische Sender- & PID-Infos",
		"m_satfinder": "Signal Finder öffnen",
		"m_update": "Nach Updates suchen (GitHub)",
		"m_about": "Über BitratePro",
		"audio_title": "Audiospur wählen",
		"audio_none": "Keine Audiospuren verfügbar.",
		"audio_switched": "Audiospur gewechselt (PID %s).",
		"diag_saved": "Diagnose gespeichert:\n/tmp/bitratepro_debug.log",
		"csv_on": "CSV-Log AKTIVIERT:\n/tmp/bitratepro_log.csv",
		"csv_off": "CSV-Log DEAKTIVIERT.",
		"upd_latest": "Sie haben bereits die neueste Version (v%s).",
		"upd_available": "Neue Version v%s verfügbar (aktuell: v%s).\nJetzt installieren?",
		"upd_downloading": "Lade BitratePro v%s herunter...",
		"upd_done_restart": "BitratePro v%s installiert!\nEnigma2 GUI jetzt neu starten?",
		"upd_err_net": "Fehler bei Verbindung zu GitHub:\n",
		"upd_err_no_ipk": "Keine .ipk-Datei im Release gefunden.",
		"upd_err_install": "Installation fehlgeschlagen:\n",
		"saved_report": "Bericht gespeichert:\n/tmp/bitratepro_report.txt",
		"err_report": "Fehler beim Speichern:\n",
		"no_satfinder": "Signal Finder auf diesem Image nicht verfügbar.",
		"setup_title": f"BitratePro v{__version__} — Einstellungen ({__author__})",
	},
	"pl": {
		"title": f"BITRATE PRO v{__version__}  •  {__author__}",
		"top_hint": "[MENU] Menu  •  [NIEB] Ustawienia",
		"exit": "Wyjdź",
		"reset": "Resetuj",
		"mini_osd": "Mini OSD",
		"med_view": "Średni",
		"full_view": "Pełny",
		"settings": "Ustawienia",
		"cancel": "Anuluj",
		"save": "Zapisz",
		"defaults": "Domyślne",
		"position": "Pozycja",
		"m_pos_mini": "Przesuń pozycję: Kompaktowe Mini OSD",
		"m_pos_med": "Przesuń pozycję: Średni (Tabela)",
		"video_cap": "BITRATE WIDEO",
		"audio_cap": "BITRATE AUDIO",
		"stream_cap": "STRUMIEŃ SIECIOWY (IPTV)",
		"total_cap": "CAŁKOWITY BITRATE",
		"waiting": "Pomiar...",
		"no_service": "Brak aktywnego kanału",
		"stopped": "Kanał zatrzymany",
		"fta": "Niekodowany (FTA)",
		"crypted": "Kodowany",
		"min": "Min",
		"max": "Maks",
		"avg": "Śr.",
		"peak": "Szczyt",
		"data": "Dane",
		"time": "Czas",
		"history": "Trend bitrate (ostatnie 20 próbek)",
		"recent": "Ostatnie (kbit/s)",
		"mini_hdr": "Strumień  Akt       Min      Maks     Śr.",
		"col_stream": "Strum.",
		"col_cur": "Akt",
		"col_min": "Min",
		"col_max": "Maks",
		"col_avg": "Śr.",
		"menu_title": f"BitratePro — Menu Główne ({__author__})",
		"m_settings": "Ustawienia aplikacji",
		"m_toggle": "Zmień widok (Pełny / Średni / Kompaktowy)",
		"m_audio": "Ścieżki audio (lista / przełącz)",
		"m_ts_info": "Zaawansowany TS (TTX / Napisy / PCR / TP)",
		"ts_title": "BitratePro — Analiza TS / Transpondera",
		"ts_hint": "[OK / EXIT] Zamknij  •  [ZIELONY] Reset",
		"m_diag": "Diagnostyka demux (zapisz log)",
		"m_csv": "Log CSV: przełącz (/tmp/bitratepro_log.csv)",
		"m_reset": "Resetuj statystyki sesji",
		"m_export": "Zapisz raport (/tmp/bitratepro_report.txt)",
		"m_details": "Szczegóły techniczne kanału i PID",
		"m_satfinder": "Otwórz Signal Finder",
		"m_update": "Sprawdź aktualizacje (GitHub)",
		"m_about": "O programie (BitratePro)",
		"audio_title": "Wybierz ścieżkę audio",
		"audio_none": "Brak dostępnych ścieżek audio.",
		"audio_switched": "Przełączono ścieżkę audio (PID %s).",
		"diag_saved": "Diagnostyka zapisana:\n/tmp/bitratepro_debug.log",
		"csv_on": "Log CSV WŁĄCZONY:\n/tmp/bitratepro_log.csv",
		"csv_off": "Log CSV WYŁĄCZONY.",
		"upd_latest": "Masz najnowszą wersję (v%s).",
		"upd_available": "Dostępna nowa wersja v%s (aktualna: v%s).\nZainstalować teraz?",
		"upd_downloading": "Pobieranie i instalacja BitratePro v%s...",
		"upd_done_restart": "BitratePro v%s zainstalowany!\nZrestartować Enigma2 GUI teraz?",
		"upd_err_net": "Błąd połączenia z GitHub:\n",
		"upd_err_no_ipk": "Brak pliku .ipk w wydaniu GitHub.",
		"upd_err_install": "Błąd instalacji:\n",
		"saved_report": "Raport zapisany:\n/tmp/bitratepro_report.txt",
		"err_report": "Błąd zapisu raportu:\n",
		"no_satfinder": "Signal Finder nie jest dostępny w tym obrazie.",
		"setup_title": f"BitratePro v{__version__} — Ustawienia ({__author__})",
	},
}


def init_plugin_config():
	config.plugins.bitratepro = ConfigSubsection()
	cfg = config.plugins.bitratepro
	cfg.ui_lang = ConfigSelection(
		default="sr",
		choices=[("sr", "Srpski"), ("en", "English"), ("de", "Deutsch"), ("pl", "Polski")],
	)
	cfg.startup_mode = ConfigSelection(
		default="dashboard",
		choices=[
			("dashboard", "Puni Analizator (Dashboard)"),
			("medium", "Srednji (Tabela Min/Maks/Prosek)"),
			("compact", "Kompaktni Mini OSD (Krupni brojevi)"),
		],
	)
	cfg.osd_position = ConfigSelection(
		default="top_right",
		choices=[
			("top_right", "Gore desno / Top Right"),
			("top_left", "Gore levo / Top Left"),
			("bottom_right", "Dole desno / Bottom Right"),
			("bottom_left", "Dole levo / Bottom Left"),
		],
	)
	cfg.refresh_ms = ConfigSelection(
		default="1000",
		choices=[
			("500", "0.5 s (Brzo / Fast)"),
			("1000", "1.0 s (Standard)"),
			("2000", "2.0 s"),
			("3000", "3.0 s"),
		],
	)
	cfg.unit_mode = ConfigSelection(
		default="auto",
		choices=[
			("auto", "kbit/s + Mbit/s (Auto)"),
			("kbps", "Samo kbit/s"),
			("mbps", "Samo Mbit/s"),
		],
	)
	cfg.calc_mode = ConfigSelection(
		default="ts_payload",
		choices=[
			("ts_payload", "Čist ES Payload (184/188 TS Demux)"),
			("ts_raw", "Ukupan TS PID protok (188B TS Demux)"),
			("net_only", "Mrežni protok interfejsa (IPTV / LAN)"),
		],
	)
	cfg.theme = ConfigSelection(
		default="cyan",
		choices=[
			("cyan", "Cyber Cyan"),
			("green", "Classic Green"),
			("amber", "Amber Gold"),
			("white", "Minimal White"),
		],
	)
	cfg.font_scale = ConfigSelection(
		default="normal",
		choices=[
			("normal", "Standard (100%)"),
			("large", "Veći / Large (112%)"),
			("xlarge", "Najveći / XL (124%)"),
		],
	)
	cfg.transparency = ConfigSelection(
		default="semi",
		choices=[
			("semi", "Poluprovidna / Semi-transparent"),
			("solid", "Tamna neprovidna / Solid Dark"),
			("glass", "Staklo / High Transparency"),
		],
	)
	cfg.video_max_mbps = ConfigSelection(
		default="25",
		choices=[
			("15", "15 Mbit/s (SD / HD)"),
			("25", "25 Mbit/s (Full HD)"),
			("45", "45 Mbit/s (4K UHD)"),
			("80", "80 Mbit/s (High-Bitrate Feed)"),
		],
	)
	cfg.smoothing = ConfigYesNo(default=False)
	cfg.low_video_warn = ConfigSelection(
		default="0",
		choices=[
			("0", "Isključeno / Off"),
			("1000", "< 1000 kbit/s"),
			("2000", "< 2000 kbit/s"),
			("3000", "< 3000 kbit/s"),
			("5000", "< 5000 kbit/s"),
		],
	)
	cfg.low_snr_warn = ConfigSelection(
		default="0",
		choices=[
			("0", "Isključeno / Off"),
			("40", "< 40%"),
			("50", "< 50%"),
			("60", "< 60%"),
			("70", "< 70%"),
		],
	)
	cfg.csv_logging = ConfigYesNo(default=False)
	cfg.show_in_extensions = ConfigYesNo(default=True)
	cfg.auto_update_check = ConfigYesNo(default=True)
	cfg.auto_show = ConfigSelection(
		default="compact",
		choices=[
			("off", "Isključeno / Off"),
			("compact", "Kompaktni / Compact"),
			("medium", "Srednji (Tabela) / Medium"),
			("full", "Puni / Full"),
		],
	)
	cfg.auto_duration = ConfigSelection(
		default="infobar",
		choices=[
			("infobar", "Sa InfoBar-om / With InfoBar"),
			("5", "5 s"),
			("10", "10 s"),
			("15", "15 s"),
			("30", "30 s"),
			("0", "Stalno / Always"),
		],
	)
	cfg.mini_x = ConfigInteger(default=-1, limits=(-1, 3840))
	cfg.mini_y = ConfigInteger(default=-1, limits=(-1, 2160))
	cfg.med_x = ConfigInteger(default=-1, limits=(-1, 3840))
	cfg.med_y = ConfigInteger(default=-1, limits=(-1, 2160))
	return cfg


CFG = init_plugin_config()


def tr(key):
	lang = CFG.ui_lang.value if CFG.ui_lang.value in TR else "en"
	if key in TR[lang]:
		return TR[lang][key]
	return TR["en"].get(key, key)


def format_rate(kbps, short=False):
	if kbps is None:
		return "---"
	mode = CFG.unit_mode.value
	if mode == "mbps":
		return f"{kbps / 1000.0:.2f} Mbit/s"
	if mode == "kbps" or short:
		return f"{kbps} kbit/s"
	if kbps >= 1000:
		return f"{kbps} kbit/s ({kbps / 1000.0:.2f} Mbit/s)"
	return f"{kbps} kbit/s"


def format_duration(seconds):
	sec = max(0, int(seconds))
	hrs, rem = divmod(sec, 3600)
	mins, secs = divmod(rem, 60)
	if hrs > 0:
		return f"{hrs:02d}:{mins:02d}:{secs:02d}"
	return f"{mins:02d}:{secs:02d}"


def is_stream_relay_path(path):
	if not path:
		return False
	low = path.lower()
	return ("://127.0.0.1" in low) or ("://localhost" in low) or ("://[::1]" in low)


def extract_relay_namespace(path):
	if not path or "/" not in path:
		return -1
	tail = path.rsplit("/", 1)[-1].split(":")[0:7]
	if len(tail) >= 7:
		try:
			return int(tail[6], 16)
		except ValueError:
			pass
	return -1


def read_net_rx_bytes(loopback_only=False):
	total_rx = 0
	try:
		with open("/proc/net/dev", encoding="utf-8") as net_file:
			for line in net_file:
				if ":" not in line:
					continue
				iface, data = line.split(":", 1)
				name = iface.strip()
				if loopback_only and name != "lo":
					continue
				if not loopback_only and name == "lo":
					continue
				fields = data.split()
				if fields:
					total_rx += int(fields[0])
	except (OSError, ValueError):
		return None
	return total_rx


def format_orbital(namespace):
	if namespace <= 0:
		return "Stream"
	orb = (namespace >> 16) & 0xFFFF
	if orb == 0xEEEE:
		return "DVB-T/T2"
	if orb == 0xFFFF:
		return "DVB-C"
	if 0 < orb < 3600:
		if orb > 1800:
			return f"{(3600 - orb) / 10.0:.1f}°W"
		return f"{orb / 10.0:.1f}°E"
	return "DVB"


def find_picon_path(ref_str):
	if not ref_str:
		return None
	if getPiconName is not None:
		try:
			p_path = getPiconName(ref_str)
			if p_path and os.path.exists(p_path):
				return p_path
		except (OSError, ValueError, TypeError):
			pass
	clean = "_".join(ref_str.strip(":").split(":")[:10]) + ".png"
	search_dirs = ["/usr/share/enigma2/picon", "/picon"] + sorted(glob.glob("/media/*/*picon*"))
	for folder in search_dirs:
		candidate = os.path.join(folder, clean)
		if os.path.exists(candidate):
			return candidate
	return None


def describe_caids(caids):
	if not caids:
		return ""
	seen = []
	for caid in caids:
		family = caid & 0xFF00
		label = CA_NAMES.get(family, f"0x{caid:04X}")
		if label not in seen:
			seen.append(label)
	return ", ".join(seen[:3])

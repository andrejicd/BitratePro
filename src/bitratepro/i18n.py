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
        0x0E00: "PowerVu",
        0x1010: "Tandbeg",
        0x2710: "ADEC",
        0x1700: "Betacrypt",
        0x1710: "Verimatrix",
	0x1800: "Nagravision",
	0x2600: "BISS",
	0x4A00: "Bulcrypt",
        0x4A02: "Tongfang",
        0x4AE0: "DRE-Crypt",
        0x4AFC: "Panaccess",
        0x5580: "Bulcrypt",
        0x5600: "Verimatrix",
        0x7700: "DREGuard",
        0x7BE0: "DRE-Crypt",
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


# BITRATEPRO_ES_IT_TR_V1
TR.update({'es': {'title': 'BITRATE PRO v__VERSION__ • __AUTHOR__', 'top_hint': '[MENÚ] Menú • [AZUL] Ajustes', 'exit': 'Salir', 'reset': 'Restablecer estadísticas', 'mini_osd': 'Mini OSD', 'med_view': 'Mediano', 'full_view': 'Vista completa', 'settings': 'Ajustes', 'cancel': 'Cancelar', 'save': 'Guardar', 'defaults': 'Predeterminados', 'position': 'Posición', 'm_pos_mini': 'Mover: Mini OSD compacto', 'm_pos_med': 'Mover: vista mediana (tabla)', 'video_cap': 'BITRATE DE VÍDEO', 'audio_cap': 'BITRATE DE AUDIO', 'stream_cap': 'FLUJO DE RED (IPTV)', 'total_cap': 'BITRATE TOTAL', 'waiting': 'Midiendo...', 'no_service': 'No hay canal activo', 'stopped': 'Servicio detenido', 'fta': 'Canal libre (FTA)', 'crypted': 'Cifrado', 'min': 'Mín', 'max': 'Máx', 'avg': 'Media', 'peak': 'Pico', 'data': 'Datos', 'time': 'Tiempo', 'history': 'Tendencia del bitrate (últimas 20 muestras)', 'recent': 'Recientes (kbit/s)', 'mini_hdr': 'Flujo Actual Mín Máx Media', 'col_stream': 'Flujo', 'col_cur': 'Actual', 'col_min': 'Mín', 'col_max': 'Máx', 'col_avg': 'Media', 'menu_title': 'BitratePro - Menú principal (__AUTHOR__)', 'm_settings': 'Ajustes de la aplicación', 'm_toggle': 'Cambiar vista (completa / mediana / compacta)', 'm_audio': 'Pistas de audio (ver / cambiar)', 'm_ts_info': 'Análisis TS avanzado (TTX / Subtítulos / PCR / TP)', 'ts_title': 'BitratePro - Análisis TS / Transpondedor', 'ts_hint': '[OK / EXIT] Cerrar • [VERDE] Reiniciar', 'm_diag': 'Diagnóstico demux (guardar registro)', 'm_csv': 'Registro CSV: activar/desactivar (/tmp/bitratepro_log.csv)', 'm_reset': 'Restablecer estadísticas y contadores', 'm_export': 'Guardar informe (/tmp/bitratepro_report.txt)', 'm_details': 'Información técnica del canal y PID', 'm_satfinder': 'Abrir buscador de señal', 'm_update': 'Buscar actualizaciones (GitHub)', 'm_about': 'Acerca de BitratePro', 'audio_title': 'Seleccionar pista de audio', 'audio_none': 'No hay pistas de audio disponibles.', 'audio_switched': 'Pista de audio cambiada (PID %s).', 'diag_saved': 'Diagnóstico guardado en:\n/tmp/bitratepro_debug.log', 'csv_on': 'Registro CSV ACTIVADO:\n/tmp/bitratepro_log.csv', 'csv_off': 'Registro CSV DESACTIVADO.', 'upd_latest': 'Ya tienes la última versión (v%s).', 'upd_available': 'Nueva versión v%s disponible (actual: v%s).\n¿Instalar ahora?', 'upd_downloading': 'Descargando e instalando BitratePro v%s...', 'upd_done_restart': '¡BitratePro v%s instalado!\n¿Reiniciar la interfaz Enigma2?', 'upd_err_net': 'Error de conexión con GitHub:\n', 'upd_err_no_ipk': 'No se encontró ningún paquete .ipk en GitHub.', 'upd_err_install': 'Error de instalación:\n', 'saved_report': 'Informe guardado en:\n/tmp/bitratepro_report.txt', 'err_report': 'Error al guardar informe:\n', 'no_satfinder': 'Buscador de señal no disponible.', 'setup_title': 'BitratePro v__VERSION__ - Ajustes (__AUTHOR__)'}, 'it': {'title': 'BITRATE PRO v__VERSION__ • __AUTHOR__', 'top_hint': '[MENU] Menu • [BLU] Impostazioni', 'exit': 'Esci', 'reset': 'Azzera statistiche', 'mini_osd': 'Mini OSD', 'med_view': 'Media', 'full_view': 'Vista completa', 'settings': 'Impostazioni', 'cancel': 'Annulla', 'save': 'Salva', 'defaults': 'Predefiniti', 'position': 'Posizione', 'm_pos_mini': 'Sposta: Mini OSD compatto', 'm_pos_med': 'Sposta: vista media (tabella)', 'video_cap': 'BITRATE VIDEO', 'audio_cap': 'BITRATE AUDIO', 'stream_cap': 'FLUSSO DI RETE (IPTV)', 'total_cap': 'BITRATE TOTALE', 'waiting': 'Misurazione...', 'no_service': 'Nessun canale attivo', 'stopped': 'Servizio interrotto', 'fta': 'Canale libero (FTA)', 'crypted': 'Cifrato', 'min': 'Min', 'max': 'Max', 'avg': 'Media', 'peak': 'Picco', 'data': 'Dati', 'time': 'Tempo', 'history': 'Andamento bitrate (ultimi 20 campioni)', 'recent': 'Recenti (kbit/s)', 'mini_hdr': 'Flusso Attuale Min Max Media', 'col_stream': 'Flusso', 'col_cur': 'Attuale', 'col_min': 'Min', 'col_max': 'Max', 'col_avg': 'Media', 'menu_title': 'BitratePro - Menu principale (__AUTHOR__)', 'm_settings': 'Impostazioni applicazione', 'm_toggle': 'Cambia vista (completa / media / compatta)', 'm_audio': 'Tracce audio (visualizza / cambia)', 'm_ts_info': 'Analisi TS avanzata (TTX / Sottotitoli / PCR / TP)', 'ts_title': 'BitratePro - Analisi TS / Transponder', 'ts_hint': '[OK / EXIT] Chiudi • [VERDE] Azzera', 'm_diag': 'Diagnostica demux (salva registro)', 'm_csv': 'Registro CSV: attiva/disattiva (/tmp/bitratepro_log.csv)', 'm_reset': 'Azzera statistiche e contatori', 'm_export': 'Salva rapporto (/tmp/bitratepro_report.txt)', 'm_details': 'Dettagli tecnici canale e PID', 'm_satfinder': 'Apri ricerca segnale', 'm_update': 'Controlla aggiornamenti (GitHub)', 'm_about': 'Informazioni su BitratePro', 'audio_title': 'Seleziona traccia audio', 'audio_none': 'Nessuna traccia audio disponibile.', 'audio_switched': 'Traccia audio cambiata (PID %s).', 'diag_saved': 'Diagnostica salvata in:\n/tmp/bitratepro_debug.log', 'csv_on': 'Registro CSV ATTIVATO:\n/tmp/bitratepro_log.csv', 'csv_off': 'Registro CSV DISATTIVATO.', 'upd_latest': 'Hai già la versione più recente (v%s).', 'upd_available': 'Nuova versione v%s disponibile (attuale: v%s).\nInstallare ora?', 'upd_downloading': 'Download e installazione di BitratePro v%s...', 'upd_done_restart': 'BitratePro v%s installato!\nRiavviare la GUI Enigma2?', 'upd_err_net': 'Errore di connessione a GitHub:\n', 'upd_err_no_ipk': 'Nessun pacchetto .ipk trovato su GitHub.', 'upd_err_install': 'Errore di installazione:\n', 'saved_report': 'Rapporto salvato in:\n/tmp/bitratepro_report.txt', 'err_report': 'Errore nel salvataggio del rapporto:\n', 'no_satfinder': 'Ricerca segnale non disponibile.', 'setup_title': 'BitratePro v__VERSION__ - Impostazioni (__AUTHOR__)'}, 'tr': {'title': 'BITRATE PRO v__VERSION__ • __AUTHOR__', 'top_hint': '[MENÜ] Menü • [MAVİ] Ayarlar', 'exit': 'Çıkış', 'reset': 'İstatistikleri sıfırla', 'mini_osd': 'Mini OSD', 'med_view': 'Orta', 'full_view': 'Tam görünüm', 'settings': 'Ayarlar', 'cancel': 'İptal', 'save': 'Kaydet', 'defaults': 'Varsayılanlar', 'position': 'Konum', 'm_pos_mini': 'Taşı: Kompakt Mini OSD', 'm_pos_med': 'Taşı: Orta görünüm (tablo)', 'video_cap': 'VİDEO BİT HIZI', 'audio_cap': 'SES BİT HIZI', 'stream_cap': 'AĞ AKIŞI (IPTV)', 'total_cap': 'TOPLAM BİT HIZI', 'waiting': 'Ölçülüyor...', 'no_service': 'Etkin kanal yok', 'stopped': 'Servis durduruldu', 'fta': 'Şifresiz (FTA)', 'crypted': 'Şifreli', 'min': 'Min', 'max': 'Maks', 'avg': 'Ort', 'peak': 'Tepe', 'data': 'Veri', 'time': 'Süre', 'history': 'Bit hızı eğilimi (son 20 örnek)', 'recent': 'Son değerler (kbit/s)', 'mini_hdr': 'Akış Anlık Min Maks Ort', 'col_stream': 'Akış', 'col_cur': 'Anlık', 'col_min': 'Min', 'col_max': 'Maks', 'col_avg': 'Ort', 'menu_title': 'BitratePro - Ana menü (__AUTHOR__)', 'm_settings': 'Uygulama ayarları', 'm_toggle': 'Görünümü değiştir (tam / orta / kompakt)', 'm_audio': 'Ses parçaları (görüntüle / değiştir)', 'm_ts_info': 'Gelişmiş TS analizi (TTX / Altyazı / PCR / TP)', 'ts_title': 'BitratePro - TS / Transponder analizi', 'ts_hint': '[OK / EXIT] Kapat • [YEŞİL] Sıfırla', 'm_diag': 'Demux tanılama (günlüğü kaydet)', 'm_csv': 'CSV günlüğü: aç/kapat (/tmp/bitratepro_log.csv)', 'm_reset': 'İstatistikleri ve sayaçları sıfırla', 'm_export': 'Raporu kaydet (/tmp/bitratepro_report.txt)', 'm_details': 'Kanal ve PID teknik ayrıntıları', 'm_satfinder': 'Sinyal bulucuyu aç', 'm_update': 'Güncellemeleri denetle (GitHub)', 'm_about': 'BitratePro hakkında', 'audio_title': 'Ses parçası seç', 'audio_none': 'Kullanılabilir ses parçası yok.', 'audio_switched': 'Ses parçası değiştirildi (PID %s).', 'diag_saved': 'Tanılama kaydedildi:\n/tmp/bitratepro_debug.log', 'csv_on': 'CSV günlüğü AÇIK:\n/tmp/bitratepro_log.csv', 'csv_off': 'CSV günlüğü KAPALI.', 'upd_latest': 'En son sürüm yüklü (v%s).', 'upd_available': 'Yeni sürüm v%s mevcut (geçerli: v%s).\nŞimdi yüklensin mi?', 'upd_downloading': 'BitratePro v%s indiriliyor ve yükleniyor...', 'upd_done_restart': 'BitratePro v%s yüklendi!\nEnigma2 arayüzü yeniden başlatılsın mı?', 'upd_err_net': 'GitHub bağlantı hatası:\n', 'upd_err_no_ipk': 'GitHub sürümünde .ipk paketi bulunamadı.', 'upd_err_install': 'Yükleme hatası:\n', 'saved_report': 'Rapor kaydedildi:\n/tmp/bitratepro_report.txt', 'err_report': 'Rapor kaydetme hatası:\n', 'no_satfinder': 'Sinyal bulucu kullanılamıyor.', 'setup_title': 'BitratePro v__VERSION__ - Ayarlar (__AUTHOR__)'}})
for _lang in ("es", "it", "tr"):
	for _key in ("title", "menu_title", "setup_title"):
		TR[_lang][_key] = TR[_lang][_key].replace("__VERSION__", str(__version__)).replace("__AUTHOR__", str(__author__))

def init_plugin_config():
	config.plugins.bitratepro = ConfigSubsection()
	cfg = config.plugins.bitratepro
	cfg.ui_lang = ConfigSelection(
		default="sr",
		choices=[("sr", "Srpski"), ("en", "English"), ("de", "Deutsch"), ("pl", "Polski"), ("es", "Español"), ("it", "Italiano"), ("tr", "Türkçe")],
	)
	cfg.startup_mode = ConfigSelection(
		default="dashboard",
		choices=[
			("dashboard", "Pełny analizator (Dashboard)"),
			("medium", "Średni (Tabela Min/Maks/Standardowy)"),
			("compact", "Kompaktowy Mini OSD (Duże liczby)"),
		],
	)
	cfg.osd_position = ConfigSelection(
		default="top_right",
		choices=[
			("top_right", "Górny prawy / Top Right"),
			("top_left", "Gorny lewy / Top Left"),
			("bottom_right", "Dolny prawy / Bottom Right"),
			("bottom_left", "Dolny lewy / Bottom Left"),
		],
	)
	cfg.refresh_ms = ConfigSelection(
		default="1000",
		choices=[
			("500", "0.5 s (Szybki / Fast)"),
			("1000", "1.0 s (Standard)"),
			("2000", "2.0 s"),
			("3000", "3.0 s"),
		],
	)
	cfg.unit_mode = ConfigSelection(
		default="auto",
		choices=[
			("auto", "kbit/s + Mbit/s (Auto)"),
			("kbps", "Tylko kbit/s"),
			("mbps", "Tylko Mbit/s"),
		],
	)
	cfg.calc_mode = ConfigSelection(
		default="ts_payload",
		choices=[
			("ts_payload", "Czysty ładunek ES (184/188 TS Demux)"),
			("ts_raw", "Łączny protokół TS PID (188B TS Demux)"),
			("net_only", "Przepływ sieciowy interfejsu (IPTV / LAN)"),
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
			("large", "Większy / Large (112%)"),
			("xlarge", "Największy / XL (124%)"),
		],
	)
	cfg.transparency = ConfigSelection(
		default="semi",
		choices=[
			("semi", "Półprzezroczysty / Semi-transparent"),
			("solid", "Ciemna nieprzezroczysta / Solid Dark"),
			("glass", "Przezroczysty / High Transparency"),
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
			("0", "Wyłączone / Off"),
			("1000", "< 1000 kbit/s"),
			("2000", "< 2000 kbit/s"),
			("3000", "< 3000 kbit/s"),
			("5000", "< 5000 kbit/s"),
		],
	)
	cfg.low_snr_warn = ConfigSelection(
		default="0",
		choices=[
			("0", "Wyłączone / Off"),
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
			("off", "Wyłączone / Off"),
			("compact", "Kompaktowy / Compact"),
			("medium", "Średni (Tabela) / Medium"),
			("full", "Pełny / Full"),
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
			("0", "Ciągle / Always"),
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
	return any(tok in low for tok in ("://127.0.0.1", "://localhost", "://[::1]", "://0.0.0.0", ":17999/"))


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


# Nazwy opcji interfejsu; identyfikatory i wartosci konfiguracji pozostaja bez zmian.
OPTION_LABELS = {'en': {'startup_mode': [('dashboard', 'Full analyzer (Dashboard)'), ('medium', 'Medium (Min/Max/Avg table)'), ('compact', 'Compact Mini OSD (large numbers)')], 'osd_position': [('top_right', 'Top right'), ('top_left', 'Top left'), ('bottom_right', 'Bottom right'), ('bottom_left', 'Bottom left')], 'refresh_ms': [('500', '0.5 s (Fast)'), ('1000', '1.0 s (Standard)'), ('2000', '2.0 s'), ('3000', '3.0 s')], 'unit_mode': [('auto', 'kbit/s + Mbit/s (Auto)'), ('kbps', 'Only kbit/s'), ('mbps', 'Only Mbit/s')], 'calc_mode': [('ts_payload', 'Pure ES payload (184/188 TS Demux)'), ('ts_raw', 'Full TS PID stream (188B TS Demux)'), ('net_only', 'Network interface bitrate (IPTV / LAN)')], 'theme': [('cyan', 'Cyber Cyan'), ('green', 'Classic Green'), ('amber', 'Amber Gold'), ('white', 'Minimal White')], 'font_scale': [('normal', 'Standard (100%)'), ('large', 'Large (112%)'), ('xlarge', 'Extra large (124%)')], 'transparency': [('semi', 'Semi-transparent'), ('solid', 'Solid dark'), ('glass', 'High transparency')], 'video_max_mbps': [('15', '15 Mbit/s (SD / HD)'), ('25', '25 Mbit/s (Full HD)'), ('45', '45 Mbit/s (4K UHD)'), ('80', '80 Mbit/s (High bitrate)')], 'low_video_warn': [('0', 'Off'), ('1000', '< 1000 kbit/s'), ('2000', '< 2000 kbit/s'), ('3000', '< 3000 kbit/s'), ('5000', '< 5000 kbit/s')], 'low_snr_warn': [('0', 'Off'), ('40', '< 40%'), ('50', '< 50%'), ('60', '< 60%'), ('70', '< 70%')], 'auto_show': [('off', 'Off'), ('compact', 'Compact'), ('medium', 'Medium (table)'), ('full', 'Full')], 'auto_duration': [('infobar', 'With InfoBar'), ('5', '5 s'), ('10', '10 s'), ('15', '15 s'), ('30', '30 s'), ('0', 'Always')]}, 'de': {'startup_mode': [('dashboard', 'Vollansicht (Dashboard)'), ('medium', 'Mittlere Ansicht (Tabelle)'), ('compact', 'Kompaktes Mini-OSD')], 'osd_position': [('top_right', 'Oben rechts'), ('top_left', 'Oben links'), ('bottom_right', 'Unten rechts'), ('bottom_left', 'Unten links')], 'refresh_ms': [('500', '0,5 s (Schnell)'), ('1000', '1,0 s (Standard)'), ('2000', '2,0 s'), ('3000', '3,0 s')], 'unit_mode': [('auto', 'kbit/s + Mbit/s (Automatisch)'), ('kbps', 'Nur kbit/s'), ('mbps', 'Nur Mbit/s')], 'calc_mode': [('ts_payload', 'Reine ES-Nutzdaten (184/188 TS Demux)'), ('ts_raw', 'Gesamter TS-PID-Datenstrom (188B)'), ('net_only', 'Netzwerkdatenrate (IPTV / LAN)')], 'theme': [('cyan', 'Cyan'), ('green', 'Grün'), ('amber', 'Bernstein'), ('white', 'Weiß')], 'font_scale': [('normal', 'Standard (100 %)'), ('large', 'Groß (112 %)'), ('xlarge', 'Sehr groß (124 %)')], 'transparency': [('semi', 'Halbtransparent'), ('solid', 'Dunkel, undurchsichtig'), ('glass', 'Stark transparent')], 'video_max_mbps': [('15', '15 Mbit/s (SD / HD)'), ('25', '25 Mbit/s (Full HD)'), ('45', '45 Mbit/s (4K UHD)'), ('80', '80 Mbit/s (Hohe Bitrate)')], 'low_video_warn': [('0', 'Aus'), ('1000', '< 1000 kbit/s'), ('2000', '< 2000 kbit/s'), ('3000', '< 3000 kbit/s'), ('5000', '< 5000 kbit/s')], 'low_snr_warn': [('0', 'Aus'), ('40', '< 40 %'), ('50', '< 50 %'), ('60', '< 60 %'), ('70', '< 70 %')], 'auto_show': [('off', 'Aus'), ('compact', 'Kompakt'), ('medium', 'Mittel (Tabelle)'), ('full', 'Vollansicht')], 'auto_duration': [('infobar', 'Mit der Infoleiste'), ('5', '5 s'), ('10', '10 s'), ('15', '15 s'), ('30', '30 s'), ('0', 'Dauerhaft')]}, 'sr': {'startup_mode': [('dashboard', 'Puni analizator'), ('medium', 'Srednji prikaz (tabela)'), ('compact', 'Kompaktni Mini OSD')], 'osd_position': [('top_right', 'Gore desno'), ('top_left', 'Gore levo'), ('bottom_right', 'Dole desno'), ('bottom_left', 'Dole levo')], 'refresh_ms': [('500', '0,5 s (Brzo)'), ('1000', '1,0 s (Standard)'), ('2000', '2,0 s'), ('3000', '3,0 s')], 'unit_mode': [('auto', 'kbit/s + Mbit/s (Automatski)'), ('kbps', 'Samo kbit/s'), ('mbps', 'Samo Mbit/s')], 'calc_mode': [('ts_payload', 'Čist ES sadržaj (184/188 TS Demux)'), ('ts_raw', 'Ukupan TS PID protok (188B)'), ('net_only', 'Mrežni protok (IPTV / LAN)')], 'theme': [('cyan', 'Cijan'), ('green', 'Zelena'), ('amber', 'Ćilibar'), ('white', 'Bela')], 'font_scale': [('normal', 'Standard (100%)'), ('large', 'Veliki (112%)'), ('xlarge', 'Najveći (124%)')], 'transparency': [('semi', 'Poluprovidno'), ('solid', 'Tamno neprovidno'), ('glass', 'Visoka providnost')], 'video_max_mbps': [('15', '15 Mbit/s (SD / HD)'), ('25', '25 Mbit/s (Full HD)'), ('45', '45 Mbit/s (4K UHD)'), ('80', '80 Mbit/s (Visok protok)')], 'low_video_warn': [('0', 'Isključeno'), ('1000', '< 1000 kbit/s'), ('2000', '< 2000 kbit/s'), ('3000', '< 3000 kbit/s'), ('5000', '< 5000 kbit/s')], 'low_snr_warn': [('0', 'Isključeno'), ('40', '< 40%'), ('50', '< 50%'), ('60', '< 60%'), ('70', '< 70%')], 'auto_show': [('off', 'Isključeno'), ('compact', 'Kompaktni'), ('medium', 'Srednji (tabela)'), ('full', 'Puni')], 'auto_duration': [('infobar', 'Sa InfoBar-om'), ('5', '5 s'), ('10', '10 s'), ('15', '15 s'), ('30', '30 s'), ('0', 'Stalno')]}, 'pl': {'startup_mode': [('dashboard', 'Pełny analizator (Dashboard)'), ('medium', 'Średni (tabela Min/Maks/Śr.)'), ('compact', 'Kompaktowy Mini OSD (duże liczby)')], 'osd_position': [('top_right', 'Górny prawy'), ('top_left', 'Górny lewy'), ('bottom_right', 'Dolny prawy'), ('bottom_left', 'Dolny lewy')], 'refresh_ms': [('500', '0,5 s (szybki)'), ('1000', '1,0 s (standardowy)'), ('2000', '2,0 s'), ('3000', '3,0 s')], 'unit_mode': [('auto', 'kbit/s + Mbit/s (automatycznie)'), ('kbps', 'Tylko kbit/s'), ('mbps', 'Tylko Mbit/s')], 'calc_mode': [('ts_payload', 'Czysty ładunek ES (184/188 TS Demux)'), ('ts_raw', 'Łączny strumień TS PID (188B)'), ('net_only', 'Przepływność sieci (IPTV / LAN)')], 'theme': [('cyan', 'Cyjan'), ('green', 'Zielony'), ('amber', 'Bursztynowy'), ('white', 'Biały')], 'font_scale': [('normal', 'Standard (100%)'), ('large', 'Większy (112%)'), ('xlarge', 'Największy (124%)')], 'transparency': [('semi', 'Półprzezroczysty'), ('solid', 'Ciemny nieprzezroczysty'), ('glass', 'Wysoka przezroczystość')], 'video_max_mbps': [('15', '15 Mbit/s (SD / HD)'), ('25', '25 Mbit/s (Full HD)'), ('45', '45 Mbit/s (4K UHD)'), ('80', '80 Mbit/s (wysoki bitrate)')], 'low_video_warn': [('0', 'Wyłączone'), ('1000', '< 1000 kbit/s'), ('2000', '< 2000 kbit/s'), ('3000', '< 3000 kbit/s'), ('5000', '< 5000 kbit/s')], 'low_snr_warn': [('0', 'Wyłączone'), ('40', '< 40%'), ('50', '< 50%'), ('60', '< 60%'), ('70', '< 70%')], 'auto_show': [('off', 'Wyłączone'), ('compact', 'Kompaktowy'), ('medium', 'Średni (tabela)'), ('full', 'Pełny')], 'auto_duration': [('infobar', 'Z paskiem informacji'), ('5', '5 s'), ('10', '10 s'), ('15', '15 s'), ('30', '30 s'), ('0', 'Ciągle')]}}

def localize_config_choices():
	lang = CFG.ui_lang.value
	for key, choices in OPTION_LABELS.get(lang, OPTION_LABELS["en"]).items():
		item = getattr(CFG, key)
		current = item.value
		default = item.default
		# ConfigSelection w Enigma2 udostepnia setChoices().
		# Nie zmieniaj wyboru ani domyslnej wartosci.
		item.setChoices(choices, default=default)
		if item.value != current:
			item.value = current


# BITRATEPRO_LOCALIZED_YES_NO_V1
# Zmieniamy jedynie opisy widoczne w interfejsie, nie typy ani wartosci.
_original_localize_config_choices = localize_config_choices

def localize_config_choices():
    _original_localize_config_choices()
    names = {
        "pl": ("Nie", "Tak"),
        "en": ("No", "Yes"),
        "de": ("Nein", "Ja"),
        "sr": ("Ne", "Da"),
        'tr': ('Hayır', 'Evet'),
        'it': ('No', 'Sì'),
        'es': ('No', 'Sí'),
    }
    no_text, yes_text = names.get(CFG.ui_lang.value, names["en"])
    for key in ("show_in_extensions", "smoothing", "csv_logging", "auto_update_check"):
        option = getattr(CFG, key)
        # ConfigYesNo dziedziczy po ConfigBoolean; descriptions to etykiety False/True.
        option.descriptions = {False: no_text, True: yes_text}

# BITRATEPRO_ES_IT_TR_OPTIONS
for _lang, _labels in {'es': {'startup_mode': ['Vista completa', 'Vista mediana (tabla)', 'Mini OSD compacto'], 'osd_position': ['Arriba derecha', 'Arriba izquierda', 'Abajo derecha', 'Abajo izquierda'], 'refresh_ms': ['0,5 s (rápido)', '1,0 s (normal)', '2,0 s', '3,0 s'], 'unit_mode': ['Automático', 'Solo kbit/s', 'Solo Mbit/s'], 'calc_mode': ['Carga ES pura', 'Flujo TS PID completo', 'Red (IPTV / LAN)'], 'theme': ['Cian', 'Verde', 'Ámbar', 'Blanco'], 'font_scale': ['Normal (100%)', 'Grande (112%)', 'Muy grande (124%)'], 'transparency': ['Semitransparente', 'Oscuro opaco', 'Muy transparente'], 'video_max_mbps': ['15 Mbit/s (SD / HD)', '25 Mbit/s (Full HD)', '45 Mbit/s (4K UHD)', '80 Mbit/s (alto bitrate)'], 'low_video_warn': ['Desactivado', '< 1000 kbit/s', '< 2000 kbit/s', '< 3000 kbit/s', '< 5000 kbit/s'], 'low_snr_warn': ['Desactivado', '< 40%', '< 50%', '< 60%', '< 70%'], 'auto_show': ['Desactivado', 'Compacto', 'Mediano', 'Completo'], 'auto_duration': ['Con barra de información', '5 s', '10 s', '15 s', '30 s', 'Siempre']}, 'it': {'startup_mode': ['Vista completa', 'Vista media (tabella)', 'Mini OSD compatto'], 'osd_position': ['In alto a destra', 'In alto a sinistra', 'In basso a destra', 'In basso a sinistra'], 'refresh_ms': ['0,5 s (rapido)', '1,0 s (standard)', '2,0 s', '3,0 s'], 'unit_mode': ['Automatico', 'Solo kbit/s', 'Solo Mbit/s'], 'calc_mode': ['Payload ES puro', 'Flusso TS PID completo', 'Rete (IPTV / LAN)'], 'theme': ['Ciano', 'Verde', 'Ambra', 'Bianco'], 'font_scale': ['Normale (100%)', 'Grande (112%)', 'Molto grande (124%)'], 'transparency': ['Semitrasparente', 'Scuro opaco', 'Molto trasparente'], 'video_max_mbps': ['15 Mbit/s (SD / HD)', '25 Mbit/s (Full HD)', '45 Mbit/s (4K UHD)', '80 Mbit/s (bitrate elevato)'], 'low_video_warn': ['Disattivato', '< 1000 kbit/s', '< 2000 kbit/s', '< 3000 kbit/s', '< 5000 kbit/s'], 'low_snr_warn': ['Disattivato', '< 40%', '< 50%', '< 60%', '< 70%'], 'auto_show': ['Disattivato', 'Compatto', 'Medio', 'Completo'], 'auto_duration': ['Con barra informazioni', '5 s', '10 s', '15 s', '30 s', 'Sempre']}, 'tr': {'startup_mode': ['Tam görünüm', 'Orta görünüm (tablo)', 'Kompakt Mini OSD'], 'osd_position': ['Sağ üst', 'Sol üst', 'Sağ alt', 'Sol alt'], 'refresh_ms': ['0,5 sn (hızlı)', '1,0 sn (standart)', '2,0 sn', '3,0 sn'], 'unit_mode': ['Otomatik', 'Yalnızca kbit/s', 'Yalnızca Mbit/s'], 'calc_mode': ['Saf ES yükü', 'Tam TS PID akışı', 'Ağ (IPTV / LAN)'], 'theme': ['Camgöbeği', 'Yeşil', 'Kehribar', 'Beyaz'], 'font_scale': ['Normal (100%)', 'Büyük (112%)', 'Çok büyük (124%)'], 'transparency': ['Yarı saydam', 'Koyu opak', 'Yüksek saydamlık'], 'video_max_mbps': ['15 Mbit/s (SD / HD)', '25 Mbit/s (Full HD)', '45 Mbit/s (4K UHD)', '80 Mbit/s (yüksek bit hızı)'], 'low_video_warn': ['Kapalı', '< 1000 kbit/s', '< 2000 kbit/s', '< 3000 kbit/s', '< 5000 kbit/s'], 'low_snr_warn': ['Kapalı', '< 40%', '< 50%', '< 60%', '< 70%'], 'auto_show': ['Kapalı', 'Kompakt', 'Orta', 'Tam'], 'auto_duration': ['Bilgi çubuğuyla', '5 sn', '10 sn', '15 sn', '30 sn', 'Sürekli']}}.items():
	OPTION_LABELS[_lang] = {}
	for _key, _names in _labels.items():
		_base = OPTION_LABELS["en"][_key]
		if len(_base) != len(_names):
			raise ValueError("BitratePro: niezgodne opcje " + _key)
		OPTION_LABELS[_lang][_key] = [(pair[0], label) for pair, label in zip(_base, _names)]

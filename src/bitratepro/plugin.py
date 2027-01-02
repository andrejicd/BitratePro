from time import monotonic, strftime
from enigma import ePoint, eSize, eTimer, getDesktop, iFrontendInformation, iPlayableService, iServiceInformation
from Components.ActionMap import ActionMap
from Components.config import configfile, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.ProgressBar import ProgressBar
from Components.ServiceEventTracker import ServiceEventTracker
from Screens.ChoiceBox import ChoiceBox
from Screens.InfoBar import InfoBar
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Tools.LoadPixmap import LoadPixmap
from Plugins.Plugin import PluginDescriptor

from . import __author__, __version__
from .i18n import (
	CFG,
	VIDEO_CODECS,
	describe_caids,
	find_picon_path,
	format_duration,
	format_orbital,
	extract_relay_namespace,
	format_rate,
	is_stream_relay_path,
	read_net_rx_bytes,
	tr,
	localize_config_choices,
)
from .autoshow import AutoShowManager
from .positioner import BitrateProPositioner
from .diag import (
	CSV_LOG_PATH,
	DEBUG_LOG_PATH,
	append_csv_row,
	format_diagnostics,
	list_audio_tracks,
	write_debug_log,
)
from .pydemux import PyBitrateCalculator, PyMultiPidCalculator
try:
	from skin import parseColor as _parse_color
except ImportError:
	_parse_color = None
from .skins import _medium_metrics, build_dashboard_skin, build_medium_skin, build_mini_skin, build_setup_skin, get_theme_colors
from .ts_inspector import BitrateProTsInspector
from .updater import check_for_update

MAX_VALID_PID = 0x1FFF
VIDEO_BUFFER_SIZE = 1024 * 1024
AUDIO_BUFFER_SIZE = 64 * 1024


class _StreamStats:
	def __init__(self):
		self.cur = None
		self.min_val = None
		self.max_val = None
		self.total = 0
		self.count = 0
		self._win = []

	def reset(self):
		self.cur = None
		self.min_val = None
		self.max_val = None
		self.total = 0
		self.count = 0
		self._win = []

	def update(self, value, smooth=False):
		if value < 0:
			return
		if smooth and value > 0:
			self._win.append(value)
			if len(self._win) > 3:
				del self._win[:-3]
			value = int(round(sum(self._win) / len(self._win)))
		self.cur = value
		if value > 0:
			self.min_val = value if self.min_val is None else min(self.min_val, value)
			self.max_val = value if self.max_val is None else max(self.max_val, value)
			self.total += value
			self.count += 1
		elif self.max_val is None:
			self.max_val = 0

	@property
	def avg(self):
		if self.count <= 0:
			return 0 if self.cur == 0 else None
		return int(round(self.total / self.count))


class BitrateProSetup(ConfigListScreen, Screen):
	def __init__(self, session):
		desktop = getDesktop(0)
		desktop_w = desktop.size().width() if desktop else 1920
		self.skin = build_setup_skin(desktop_w)
		Screen.__init__(self, session)
		self.skinName = "BitrateProSetup"

		self._entries = []
		self._last_lang = CFG.ui_lang.value
		ConfigListScreen.__init__(self, self._entries, session=session, on_change=self._on_value_changed)

		self["title_label"] = Label(tr("setup_title"))
		self["description"] = Label("")
		self["key_red"] = Label(tr("cancel"))
		self["key_green"] = Label(tr("save"))
		self["key_yellow"] = Label(tr("defaults"))
		self["key_blue"] = Label(tr("position"))

		self["setupActions"] = ActionMap(
			["SetupActions", "ColorActions"],
			{
				"cancel": self.keyCancel,
				"red": self.keyCancel,
				"green": self.keySave,
				"save": self.keySave,
				"yellow": self.keyDefaults,
				"blue": self.keyPosition,
				"ok": self.keySave,
			},
			-2,
		)
		self._build_entries()
		if hasattr(self["config"], "onSelectionChanged") and self._refresh_help not in self["config"].onSelectionChanged:
			self["config"].onSelectionChanged.append(self._refresh_help)
		self.onLayoutFinish.append(self._refresh_help)

	def _build_entries(self):
		if CFG.ui_lang.value == "sr":
			specs = [
				("Prikaz protoka pri promeni kanala (Uklj./Isklj.)", CFG.auto_show, "Uključi ili isključi automatski prikaz pri šaltanju kanala (Isključeno / Kompaktni / Srednji / Puni)."),
				("Trajanje automatskog prikaza", CFG.auto_duration, "Koliko dugo ostaje automatski prikaz nakon promene kanala."),
				("Jezik aplikacije", CFG.ui_lang, "Izaberite jezik korisničkog interfejsa (Srpski, Engleski, Poljski, Nemački, Španski, Italijanski, Turski)."),
				("Podrazumevani prikaz pri pokretanju", CFG.startup_mode, "Puni Analizator, Srednji (tabela) ili Kompaktni prikaz."),
				("Pozicija Mini OSD prozora", CFG.osd_position, "Ugao ekrana u kom stoji Mini OSD preko TV slike."),
				("Interval osvežavanja", CFG.refresh_ms, "Koliko često se preračunava i prikazuje trenutni protok."),
				("Jedinice prikaza protoka", CFG.unit_mode, "Automatski prikazuje kbit/s + Mbit/s ili samo izabranu jedinicu."),
				("Metoda merenja protoka", CFG.calc_mode, "Čist ES Payload (184/188) daje najtačniji video/audio protok."),
				("Providnost pozadine", CFG.transparency, "Nivo providnosti pozadine glavnog prozora i Mini OSD-a."),
				("Maksimalna skala Video trake", CFG.video_max_mbps, "Gornja granica trake video protoka (25 Mbit/s za FHD, 45+ za 4K)."),
				("Prikaži na Plavom dugmetu (Extensions)", CFG.show_in_extensions, "Omogućava brz poziv aplikacije iz Extensions menija."),
				("Tema boja", CFG.theme, "Izaberite temu boja interfejsa (Cyan, Green, Amber, White)."),
				("Veličina fonta (Srednji / Kompaktni)", CFG.font_scale, "Skaliranje fontova u kompaktnom i srednjem prikazu."),
				("Ublažavanje skokova (Smoothing)", CFG.smoothing, "Pokretni prosek poslednja 3 uzorka za mirniji prikaz."),
				("Upozorenje za nizak video protok", CFG.low_video_warn, "Oboji video protok crveno kad padne ispod praga."),
				("Upozorenje za slab signal (SNR)", CFG.low_snr_warn, "Oboji SNR crveno kad padne ispod zadatog procenta."),
				("CSV logovanje merenja", CFG.csv_logging, "Upisuje uzorke u /tmp/bitratepro_log.csv."),
				("Automatska provera ažuriranja", CFG.auto_update_check, "Jednom dnevno tiho proverava nove verzije na GitHub-u."),
			]
		elif CFG.ui_lang.value == "pl":
			specs = [
				('Pokaż bitrate przy zmianie kanału (Wł./Wył.)', CFG.auto_show, 'Włącz lub wyłącz automatyczne wyświetlanie przy zmianie kanału (Wyłączony / Kompaktowy / Średni / Pełny).'),
				('Czas trwania automatycznego wyświetlania', CFG.auto_duration, 'Jak długo automatyczny podgląd zostaje po zmianie kanału.'),
				('Język aplikacji', CFG.ui_lang, 'Wybierz język interfejsu użytkownika.'),
				('Domyślny widok startowy', CFG.startup_mode, 'Otwórz pełny analizator, średnią tabelę lub kompaktowy widok dużych liczb przy uruchamianiu.'),
				('Pozycja ekranu Mini OSD', CFG.osd_position, 'Róg ekranu używany, gdy aktywny jest tryb Compact Mini OSD.'),
				('Interwał odświeżania', CFG.refresh_ms, "Jak często odświeżane są wartości i wskaźniki bitrate'u."),
				('Jednostki wyświetlania przepływności', CFG.unit_mode, 'Pokaż automatycznie kbit/s + Mbit/s, tylko kbit/s lub tylko Mbit/s.'),
				('Tryb silnika pomiarowego', CFG.calc_mode, 'Czysty ładunek ES (184/188 TS Demux) działa dokładnie na wszystkich dekoderach DVB.'),
				('Przezroczystość okna', CFG.transparency, 'Dopasuj przezroczystość tła dla okien Panelu i Mini OSD.'),
				('Maksymalna skala paska wideo', CFG.video_max_mbps, 'Maksymalny zakres wskaźnika przepływności wideo (25 Mbit/s FHD, 45+ 4K).'),
				('Pokaż w menu rozszerzeń', CFG.show_in_extensions, 'Pokaż BitratePro w szybkim menu Rozszerzeń (niebieski przycisk).'),
				('Motyw kolorystyczny', CFG.theme, 'Wybierz paletę kolorów interfejsu (Cyjan, Zielony, Bursztynowy, Biały).'),
				('Skala czcionki (Średnia / Zwięzła)', CFG.font_scale, 'Dopasuj rozmiar tekstu w widokach Średnim i Kompaktowym.'),
				('Wygładzanie (średnia z 3 próbek)', CFG.smoothing, 'Wygładź krótkie spadki VBR/bufora, używając średniej kroczącej z 3 próbek.'),
				('Ostrzeżenie o niskim bitrate wideo', CFG.low_video_warn, 'Podświetl bitrate wideo na czerwono, gdy jest poniżej progu.'),
				('Ostrzeżenie o niskim sygnale (SNR)', CFG.low_snr_warn, 'Podświetl SNR na czerwono, gdy jest poniżej progu.'),
				('Logowanie pomiarów w CSV', CFG.csv_logging, 'Dodaj próbki do /tmp/bitratepro_log.csv.'),
				('Automatyczne sprawdzanie aktualizacji', CFG.auto_update_check, 'Sprawdzaj codziennie w tle dostępność nowych wersji na GitHubie.'),
			]
		elif CFG.ui_lang.value == "de":
			specs = [
				('Bitrate beim Senderwechsel (Ein/Aus)', CFG.auto_show, 'Automatische Anzeige beim Senderwechsel ein- oder ausschalten (Aus / Kompakt / Mittel / Voll).'),
				('Anzeigedauer beim Senderwechsel', CFG.auto_duration, 'Dauer der automatischen Einblendung einstellen.'),
				('Anwendungssprache', CFG.ui_lang, 'Sprache der Benutzeroberfläche auswählen.'),
				('Standardansicht beim Start', CFG.startup_mode, 'Vollansicht, mittlere Tabelle oder kompaktes Mini-OSD beim Start öffnen.'),
				('Position des Mini-OSD', CFG.osd_position, 'Bildschirmecke für das Mini-OSD auswählen.'),
				('Aktualisierungsintervall', CFG.refresh_ms, 'Intervall für die Aktualisierung der Bitratenwerte.'),
				('Einheiten der Bitrate', CFG.unit_mode, 'Automatische Anzeige oder nur kbit/s bzw. Mbit/s.'),
				('Messmethode', CFG.calc_mode, 'Messmethode für DVB- und Netzwerkstreams auswählen.'),
				('Fenstertransparenz', CFG.transparency, 'Transparenz der Hauptansicht und des Mini-OSD anpassen.'),
				('Maximalwert der Videoanzeige', CFG.video_max_mbps, 'Maximalwert der Videobitratenanzeige festlegen.'),
				('Im Erweiterungsmenü anzeigen', CFG.show_in_extensions, 'BitratePro im Erweiterungsmenü anzeigen.'),
				('Farbschema', CFG.theme, 'Farbschema der Benutzeroberfläche auswählen.'),
				('Schriftgröße (Mittel / Kompakt)', CFG.font_scale, 'Schriftgröße der mittleren und kompakten Ansicht anpassen.'),
				('Messwerte glätten (3 Werte)', CFG.smoothing, 'Gleitenden Durchschnitt aus drei Messwerten verwenden.'),
				('Warnung bei niedriger Videobitrate', CFG.low_video_warn, 'Videobitrate unter dem Grenzwert rot markieren.'),
				('Warnung bei schwachem Signal (SNR)', CFG.low_snr_warn, 'SNR unter dem Grenzwert rot markieren.'),
				('CSV-Messprotokoll', CFG.csv_logging, 'Messwerte in /tmp/bitratepro_log.csv speichern.'),
				('Automatisch nach Updates suchen', CFG.auto_update_check, 'Einmal täglich im Hintergrund nach neuen Versionen auf GitHub suchen.'),
			]
		elif CFG.ui_lang.value == 'es':
			specs = [
				('Mostrar bitrate al cambiar canal (Act./Desact.)', CFG.auto_show, 'Activa o desactiva la visualización automática al cambiar de canal.'),
				('Duración de la visualización', CFG.auto_duration, 'Tiempo de visualización automática.'),
				('Idioma de la aplicación', CFG.ui_lang, 'Selecciona el idioma de la interfaz.'),
				('Vista inicial predeterminada', CFG.startup_mode, 'Selecciona la vista al iniciar.'),
				('Posición del Mini OSD', CFG.osd_position, 'Elige la esquina de la pantalla.'),
				('Intervalo de actualización', CFG.refresh_ms, 'Frecuencia de actualización del bitrate.'),
				('Unidades de bitrate', CFG.unit_mode, 'Elige las unidades mostradas.'),
				('Método de medición', CFG.calc_mode, 'Selecciona el método de medición.'),
				('Transparencia de ventana', CFG.transparency, 'Ajusta la transparencia del fondo.'),
				('Escala máxima de vídeo', CFG.video_max_mbps, 'Límite del indicador de bitrate de vídeo.'),
				('Mostrar en extensiones', CFG.show_in_extensions, 'Muestra BitratePro en el menú de extensiones.'),
				('Tema de colores', CFG.theme, 'Selecciona la paleta de colores.'),
				('Tamaño de fuente', CFG.font_scale, 'Ajusta el tamaño de letra.'),
				('Suavizado (media de 3 muestras)', CFG.smoothing, 'Suaviza las variaciones del bitrate.'),
				('Alerta de bitrate de vídeo bajo', CFG.low_video_warn, 'Resalta en rojo por debajo del umbral.'),
				('Alerta de señal baja (SNR)', CFG.low_snr_warn, 'Resalta SNR en rojo por debajo del umbral.'),
				('Registro de mediciones CSV', CFG.csv_logging, 'Guarda muestras en /tmp/bitratepro_log.csv.'),
				('Buscar actualizaciones automáticamente', CFG.auto_update_check, 'Comprueba GitHub una vez al día en segundo plano.'),
			]

		elif CFG.ui_lang.value == 'it':
			specs = [
				('Mostra bitrate al cambio canale (Att./Disatt.)', CFG.auto_show, 'Attiva o disattiva la visualizzazione automatica al cambio canale.'),
				('Durata visualizzazione', CFG.auto_duration, 'Durata della visualizzazione automatica.'),
				('Lingua applicazione', CFG.ui_lang, 'Seleziona la lingua dell’interfaccia.'),
				('Vista iniziale predefinita', CFG.startup_mode, 'Seleziona la vista all’avvio.'),
				('Posizione Mini OSD', CFG.osd_position, 'Scegli l’angolo dello schermo.'),
				('Intervallo di aggiornamento', CFG.refresh_ms, 'Frequenza di aggiornamento del bitrate.'),
				('Unità bitrate', CFG.unit_mode, 'Scegli le unità visualizzate.'),
				('Metodo di misurazione', CFG.calc_mode, 'Seleziona il metodo di misurazione.'),
				('Trasparenza finestra', CFG.transparency, 'Regola la trasparenza dello sfondo.'),
				('Scala massima video', CFG.video_max_mbps, 'Limite dell’indicatore bitrate video.'),
				('Mostra nelle estensioni', CFG.show_in_extensions, 'Mostra BitratePro nel menu estensioni.'),
				('Tema colori', CFG.theme, 'Seleziona la palette colori.'),
				('Dimensione carattere', CFG.font_scale, 'Regola la dimensione del testo.'),
				('Smussamento (media di 3 campioni)', CFG.smoothing, 'Riduce le oscillazioni del bitrate.'),
				('Avviso bitrate video basso', CFG.low_video_warn, 'Evidenzia in rosso sotto la soglia.'),
				('Avviso segnale basso (SNR)', CFG.low_snr_warn, 'Evidenzia SNR in rosso sotto la soglia.'),
				('Registro misurazioni CSV', CFG.csv_logging, 'Salva campioni in /tmp/bitratepro_log.csv.'),
				('Controllo automatico aggiornamenti', CFG.auto_update_check, 'Controlla GitHub una volta al giorno in background.'),
			]

		elif CFG.ui_lang.value == 'tr':
			specs = [
				('Kanal değişiminde bit hızı (Açık/Kapalı)', CFG.auto_show, 'Kanal değişiminde otomatik gösterimi açıp kapatın.'),
				('Otomatik gösterim süresi', CFG.auto_duration, 'Otomatik gösterimin süresini ayarlayın.'),
				('Uygulama dili', CFG.ui_lang, 'Arayüz dilini seçin.'),
				('Varsayılan başlangıç görünümü', CFG.startup_mode, 'Başlangıçta açılacak görünümü seçin.'),
				('Mini OSD konumu', CFG.osd_position, 'Ekran köşesini seçin.'),
				('Yenileme aralığı', CFG.refresh_ms, 'Bit hızı güncelleme sıklığı.'),
				('Bit hızı birimleri', CFG.unit_mode, 'Görüntülenen birimleri seçin.'),
				('Ölçüm yöntemi', CFG.calc_mode, 'Ölçüm yöntemini seçin.'),
				('Pencere saydamlığı', CFG.transparency, 'Arka plan saydamlığını ayarlayın.'),
				('Video göstergesi üst sınırı', CFG.video_max_mbps, 'Video bit hızı göstergesinin üst sınırı.'),
				('Uzantılar menüsünde göster', CFG.show_in_extensions, 'BitratePro uygulamasını uzantılar menüsünde göster.'),
				('Renk teması', CFG.theme, 'Arayüz renklerini seçin.'),
				('Yazı tipi boyutu', CFG.font_scale, 'Metin boyutunu ayarlayın.'),
				('Yumuşatma (3 örnek ortalaması)', CFG.smoothing, 'Bit hızı dalgalanmalarını yumuşatır.'),
				('Düşük video bit hızı uyarısı', CFG.low_video_warn, 'Eşik altındaki değeri kırmızı göster.'),
				('Düşük sinyal (SNR) uyarısı', CFG.low_snr_warn, 'Eşik altındaki SNR değerini kırmızı göster.'),
				('CSV ölçüm günlüğü', CFG.csv_logging, 'Örnekleri /tmp/bitratepro_log.csv dosyasına kaydet.'),
				('Otomatik güncelleme kontrolü', CFG.auto_update_check, 'GitHub sürümlerini günde bir kez arka planda denetle.'),
			]
		else:
			specs = [
				("Show bitrate on channel change (On/Off)", CFG.auto_show, "Enable or disable automatic bitrate popup on channel zap (Off / Compact / Medium / Full)."),
				("Auto-show duration", CFG.auto_duration, "How long the automatic overlay stays visible after zapping."),
				("Application Language", CFG.ui_lang, "Choose user interface language (7 languages available)."),
				("Default Startup View", CFG.startup_mode, "Open Full Analyzer, Medium table, or Compact big-number view on startup."),
				("Mini OSD Screen Position", CFG.osd_position, "Screen corner used when Compact Mini OSD mode is active."),
				("Refresh Interval", CFG.refresh_ms, "How frequently bitrate values and gauges are refreshed."),
				("Bitrate Display Units", CFG.unit_mode, "Show automatic kbit/s + Mbit/s, only kbit/s, or only Mbit/s."),
				("Measurement Engine Mode", CFG.calc_mode, "Pure ES Payload (184/188 TS Demux) works accurately on all DVB boxes."),
				("Window Transparency", CFG.transparency, "Adjust background opacity for Dashboard and Mini OSD windows."),
				("Video Bar Max Scale", CFG.video_max_mbps, "Maximum range of the video bitrate gauge (25 Mbit/s FHD, 45+ 4K)."),
				("Show in Extensions Menu", CFG.show_in_extensions, "Show BitratePro in quick Extensions menu (Blue button)."),
				("Color theme", CFG.theme, "Select interface color palette (Cyan, Green, Amber, White)."),
				("Font scale (Medium / Compact)", CFG.font_scale, "Adjust text size in Medium and Compact views."),
				("Sample smoothing (3-sample avg)", CFG.smoothing, "Smooth brief VBR/buffer drops using a 3-sample moving average."),
				("Low video bitrate alert", CFG.low_video_warn, "Highlight video bitrate in red when below threshold."),
				("Low signal (SNR) alert", CFG.low_snr_warn, "Highlight SNR in red when below threshold."),
				("CSV measurement logging", CFG.csv_logging, "Append samples to /tmp/bitratepro_log.csv."),
				("Auto-check for updates", CFG.auto_update_check, "Silently check GitHub once per day for new releases."),
			]
		localize_config_choices()
		self._entries = [getConfigListEntry(lbl, item, desc) for lbl, item, desc in specs]
		self["config"].list = self._entries
		self["config"].setList(self._entries)

	def _on_value_changed(self):
		if CFG.ui_lang.value != self._last_lang:
			self._last_lang = CFG.ui_lang.value
			idx = self["config"].getCurrentIndex()
			self._build_entries()
			self["config"].setCurrentIndex(idx)
			self["title_label"].setText(tr("setup_title"))
			self["key_red"].setText(tr("cancel"))
			self["key_green"].setText(tr("save"))
			self["key_yellow"].setText(tr("defaults"))
			self["key_blue"].setText(tr("position"))
		self._refresh_help()

	def _refresh_help(self):
		current = self["config"].getCurrent()
		if current and len(current) >= 3:
			self["description"].setText(current[2])

	def keyPosition(self):
		options = [
			(tr("m_pos_mini"), "compact"),
			(tr("m_pos_med"), "medium"),
		]
		self.session.openWithCallback(self._on_pos_choice, ChoiceBox, title=tr("position"), list=options)

	def _on_pos_choice(self, choice):
		if choice:
			self.session.open(BitrateProPositioner, target_mode=choice[1])

	def keyDefaults(self):
		for item in (
			CFG.ui_lang,
			CFG.startup_mode,
			CFG.osd_position,
			CFG.refresh_ms,
			CFG.unit_mode,
			CFG.calc_mode,
			CFG.transparency,
			CFG.video_max_mbps,
			CFG.show_in_extensions,
			CFG.auto_show,
			CFG.auto_duration,
			CFG.theme,
			CFG.font_scale,
			CFG.smoothing,
			CFG.low_video_warn,
			CFG.low_snr_warn,
			CFG.csv_logging,
			CFG.auto_update_check,
		):
			item.value = item.default
		self._last_lang = None
		self._on_value_changed()

	def keySave(self):
		for entry in self["config"].list:
			entry[1].save()
		CFG.save()
		configfile.save()
		self.close(True)

	def keyCancel(self):
		for entry in self["config"].list:
			entry[1].cancel()
		self.close(False)


class BitrateProScreen(Screen):
	def __init__(self, session, view_mode=None, shared_session=None, overlay=False):
		desktop = getDesktop(0)
		dw = desktop.size().width() if desktop else 1920
		dh = desktop.size().height() if desktop else 1080
		mode = view_mode or CFG.startup_mode.value
		if mode == "compact":
			cpos = (CFG.mini_x.value, CFG.mini_y.value)
			self.skin = build_mini_skin(dw, dh, CFG.osd_position.value, CFG.transparency.value, overlay=overlay, custom_pos=cpos)
			s_name = "BitrateProMini"
		elif mode == "medium":
			cpos = (CFG.med_x.value, CFG.med_y.value)
			self.skin = build_medium_skin(dw, dh, CFG.osd_position.value, CFG.transparency.value, overlay=overlay, custom_pos=cpos)
			s_name = "BitrateProMedium"
		else:
			self.skin = build_dashboard_skin(dw, CFG.transparency.value)
			s_name = "BitrateProDashboard"

		Screen.__init__(self, session)
		self.skinName = s_name

		self._state = {
			"view_mode": mode,
			"overlay": overlay,
			"is_fhd": dw >= 1920,
			"video_calc": None,
			"audio_calc": None,
			"stream_key": None,
			"is_iptv": False,
			"engine": "DVB ES-PAYLOAD",
			"snapshot": None,
		}
		self._stats = shared_session if shared_session is not None else self._new_stats_dict()
		self._timers = {
			"net": eTimer(),
			"net_conn": None,
			"sig": eTimer(),
			"sig_conn": None,
			"rx": None,
			"ts": None,
			"active": False,
		}
		self._meta = {"name": "---", "provider": "---", "res_codec": "---", "pids": "---", "ca": "---", "ref": ""}

		self._init_widgets()
		self._bind_timers()
		self._bind_actions()

		self._tracker = ServiceEventTracker(
			screen=self,
			eventmap={
				iPlayableService.evStart: self._on_service_event,
				iPlayableService.evUpdatedInfo: self._on_service_event,
				iPlayableService.evEOF: self._on_service_stopped,
				iPlayableService.evEnd: self._on_service_stopped,
			},
		)
		self.onLayoutFinish.append(self._on_layout_ready)
		self.onClose.append(self._cleanup)

	@staticmethod
	def _new_stats_dict():
		return {
			"video": _StreamStats(),
			"audio": _StreamStats(),
			"net": _StreamStats(),
			"peak_total": 0,
			"bytes_accum": 0.0,
			"start_ts": monotonic(),
			"last_sample_ts": monotonic(),
			"history": [],
		}

	def _init_widgets(self):
		mode = self._state["view_mode"]
		is_float = mode in ("compact", "medium")
		yellow_lbl = {"dashboard": tr("med_view"), "medium": tr("mini_osd"), "compact": tr("full_view")}[mode]
		self["video_bar"] = ProgressBar()
		if not (is_float and self._state["overlay"]):
			self["key_red"] = Label(tr("exit"))
			self["key_green"] = Label(tr("reset"))
			self["key_yellow"] = Label(yellow_lbl)
			self["key_blue"] = Label(tr("settings"))
		if mode == "compact":
			self["mini_v_lbl"] = Label("Video")
			self["mini_v_val"] = Label("---")
			self["mini_a_lbl"] = Label("Audio")
			self["mini_a_val"] = Label("---")
			self["mini_t_lbl"] = Label("Ukupno" if CFG.ui_lang.value == "sr" else ("Łącznie" if CFG.ui_lang.value == "pl" else "Total"))
			self["mini_t_val"] = Label("---")
			return
		if mode == "medium":
			self["ch_name"] = Label(tr("waiting"))
			self["stream_info"] = Label("---")
			self["total_live"] = Label("---")
			self["mh_lbl"] = Label(tr("col_stream"))
			self["mh_cur"] = Label(tr("col_cur"))
			self["mh_min"] = Label(tr("col_min"))
			self["mh_max"] = Label(tr("col_max"))
			self["mh_avg"] = Label(tr("col_avg"))
			for pref, lbl in (("mv", "Video"), ("ma", "Audio")):
				self[f"{pref}_lbl"] = Label(lbl)
				self[f"{pref}_cur"] = Label("---")
				self[f"{pref}_min"] = Label("-")
				self[f"{pref}_max"] = Label("-")
				self[f"{pref}_avg"] = Label("-")
			for i in range(16):
				self[f"mbar_{i}"] = Label("")
			return
		self["ch_name"] = Label(tr("waiting"))
		self["stream_info"] = Label("---")
		self["total_live"] = Label("---")
		self["app_title"] = Label(tr("title"))
		self["engine_badge"] = Label("[DVB ES-PAYLOAD]")
		self["top_hint"] = Label(tr("top_hint"))
		self["picon"] = Pixmap()
		self["ch_provider"] = Label("---")
		self["ch_pids"] = Label("---")
		self["snr_label"] = Label("SNR: ---")
		self["snr_bar"] = ProgressBar()
		self["agc_label"] = Label("AGC: ---")
		self["agc_bar"] = ProgressBar()
		self["ca_badge"] = Label("---")
		self["video_caption"] = Label(tr("video_cap"))
		self["video_live"] = Label("---")
		self["video_stats"] = Label("---")
		self["audio_caption"] = Label(tr("audio_cap"))
		self["audio_live"] = Label("---")
		self["audio_bar"] = ProgressBar()
		self["audio_stats"] = Label("---")
		self["total_caption"] = Label(tr("total_cap"))
		self["session_stats"] = Label("---")
		self["history_label"] = Label(tr("history"))
		self["history_text"] = Label("---")
		for idx in range(20):
			self[f"hbar_{idx}"] = Label("")

	def _bind_actions(self):
		self["actions"] = ActionMap(
			["OkCancelActions", "ColorActions", "DirectionActions", "MenuActions", "EPGSelectActions"],
			{
				"ok": self._on_ok_pressed,
				"cancel": self.exitViewer,
				"red": self.exitViewer,
				"green": self.resetStats,
				"yellow": self.toggleViewMode,
				"blue": self.openSettings,
				"menu": self.openMainMenu,
				"info": self.showTechDetails,
				"epg": self.showTechDetails,
				"up": self.zapUp,
				"down": self.zapDown,
				"right": self.zapUp,
				"left": self.zapDown,
			},
			-1,
		)

	def _bind_timers(self):
		nt = self._timers["net"]
		if hasattr(nt, "callback"):
			nt.callback.append(self._poll_network_bitrate)
		elif hasattr(nt, "timeout"):
			self._timers["net_conn"] = nt.timeout.connect(self._poll_network_bitrate)

		st = self._timers["sig"]
		if hasattr(st, "callback"):
			st.callback.append(self._refresh_signal)
		elif hasattr(st, "timeout"):
			self._timers["sig_conn"] = st.timeout.connect(self._refresh_signal)

	def _on_layout_ready(self):
		self._timers["sig"].start(1000, False)
		self._start_monitoring(force_reset=False)
		self._refresh_signal()
		if not self._state["overlay"] and self._state["view_mode"] == "dashboard":
			check_for_update(self.session, auto_check=True)

	def exitViewer(self):
		self.close(None, None)

	def _on_ok_pressed(self):
		if self._state["view_mode"] == "compact":
			self.exitViewer()
		else:
			self.openMainMenu()

	def _stop_calculators(self):
		for key in ("video_calc", "audio_calc", "multi_calc", "extra_ts_calc"):
			calc = self._state.get(key)
			if calc is not None:
				if hasattr(calc, "stop"):
					calc.stop()
				elif hasattr(calc, "callback"):
					del calc.callback[:]
				self._state[key] = None
		if self._timers["active"]:
			self._timers["net"].stop()
			self._timers["active"] = False
		self._timers["rx"] = None
		self._timers["ts"] = None
		self._state["extra_key"] = ()

	def _cleanup(self):
		self._stop_calculators()
		self._timers["sig"].stop()
		nt = self._timers["net"]
		if hasattr(nt, "callback") and self._poll_network_bitrate in nt.callback:
			nt.callback.remove(self._poll_network_bitrate)
		st = self._timers["sig"]
		if hasattr(st, "callback") and self._refresh_signal in st.callback:
			st.callback.remove(self._refresh_signal)
		self._timers["net_conn"] = None
		self._timers["sig_conn"] = None

	def resetStats(self):
		for key in ("video", "audio", "net"):
			self._stats[key].reset()
		self._stats["peak_total"] = 0
		self._stats["bytes_accum"] = 0.0
		self._stats["start_ts"] = monotonic()
		self._stats["last_sample_ts"] = monotonic()
		self._stats["history"] = []
		self._refresh_labels()

	def toggleViewMode(self):
		cycle = {"dashboard": "medium", "medium": "compact", "compact": "dashboard"}
		target = cycle.get(self._state["view_mode"], "dashboard")
		shared = self._stats
		self._cleanup()
		self.close(target, shared)

	def _open_positioner(self, target_mode):
		self.session.openWithCallback(self._on_position_saved, BitrateProPositioner, target_mode=target_mode)

	def _on_position_saved(self, saved=False):
		if saved and self._state["view_mode"] in ("compact", "medium"):
			mode = self._state["view_mode"]
			shared = self._stats
			self._cleanup()
			self.close(mode, shared)

	def openSettings(self):
		self._state["snapshot"] = (
			CFG.ui_lang.value,
			CFG.osd_position.value,
			CFG.refresh_ms.value,
			CFG.calc_mode.value,
			CFG.transparency.value,
			CFG.theme.value,
			CFG.font_scale.value,
		)
		self.session.openWithCallback(self._on_settings_closed, BitrateProSetup)

	def _on_settings_closed(self, saved=False):
		if not saved:
			return
		snap = self._state.get("snapshot") or (None,) * 7
		need_reopen = (
			snap[4] != CFG.transparency.value
			or snap[0] != CFG.ui_lang.value
			or snap[5] != CFG.theme.value
			or (self._state["view_mode"] in ("compact", "medium") and (snap[1] != CFG.osd_position.value or snap[6] != CFG.font_scale.value))
		)
		if need_reopen:
			mode = self._state["view_mode"]
			shared = self._stats
			self._cleanup()
			self.close(mode, shared)
			return
		if snap[2] != CFG.refresh_ms.value or snap[3] != CFG.calc_mode.value:
			self._start_monitoring(force_reset=True)
		else:
			self._refresh_labels()

	def openMainMenu(self):
		options = [
			(tr("m_settings"), "settings"),
			(tr("m_pos_mini"), "pos_mini"),
			(tr("m_pos_med"), "pos_med"),
			(tr("m_toggle"), "toggle"),
			(tr("m_audio"), "audio_tracks"),
			(tr("m_ts_info"), "ts_info"),
			(tr("m_diag"), "diag"),
			(tr("m_csv"), "csv_toggle"),
			(tr("m_reset"), "reset"),
			(tr("m_export"), "export"),
			(tr("m_details"), "details"),
			(tr("m_satfinder"), "satfinder"),
			(tr("m_update"), "update"),
			(tr("m_about"), "about"),
		]
		self.session.openWithCallback(self._on_menu_choice, ChoiceBox, title=tr("menu_title"), list=options)

	def _on_menu_choice(self, choice):
		if not choice:
			return
		handlers = {
			"settings": self.openSettings,
			"pos_mini": lambda: self._open_positioner("compact"),
			"pos_med": lambda: self._open_positioner("medium"),
			"toggle": self.toggleViewMode,
			"audio_tracks": self.openAudioTracks,
			"ts_info": self.openTsInspector,
			"diag": self.showDiagnostics,
			"csv_toggle": self.toggleCsvLog,
			"reset": self.resetStats,
			"export": self.exportReport,
			"details": self.showTechDetails,
			"satfinder": self._open_satfinder,
			"update": lambda: check_for_update(self.session, auto_check=False),
			"about": self._show_about,
		}
		fn = handlers.get(choice[1])
		if fn:
			fn()

	def _open_satfinder(self):
		for mod_path, cls_name in (
			("Plugins.SystemPlugins.Satfinder.plugin", "Satfinder"),
			("Plugins.SystemPlugins.SignalFinder.plugin", "SignalFinderMultistreamT2MI"),
			("Screens.Satfinder", "Satfinder"),
		):
			try:
				mod = __import__(mod_path, fromlist=[cls_name])
				self.session.open(getattr(mod, cls_name))
				return
			except (ImportError, AttributeError):
				continue
		self.session.open(MessageBox, tr("no_satfinder"), MessageBox.TYPE_INFO, timeout=4)

	def openAudioTracks(self):
		service = self.session.nav.getCurrentService()
		tracks = list_audio_tracks(service)
		if not tracks:
			self.session.open(MessageBox, tr("audio_none"), MessageBox.TYPE_INFO, timeout=4)
			return
		items = []
		for t in tracks:
			mark = "✓ " if t["active"] else "   "
			lang = f" [{t['lang']}]" if t["lang"] else ""
			items.append((f"{mark}{t['desc']}{lang}  (PID {t['pid']})", t))
		self.session.openWithCallback(self._on_audio_track_selected, ChoiceBox, title=tr("audio_title"), list=items)

	def _on_audio_track_selected(self, choice):
		if not choice:
			return
		trk = choice[1]
		service = self.session.nav.getCurrentService()
		if service and hasattr(service, "audioTracks"):
			audio = service.audioTracks()
			if audio:
				audio.selectTrack(trk["index"])
				self.session.open(MessageBox, tr("audio_switched") % trk["pid"], MessageBox.TYPE_INFO, timeout=3)
				self._start_monitoring(force_reset=False)

	def openTsInspector(self):
		self.session.open(BitrateProTsInspector)

	def showDiagnostics(self):
		v_calc = self._state.get("video_calc")
		a_calc = self._state.get("audio_calc")
		m_calc = self._state.get("multi_calc")
		v_d = v_calc.get_diag() if v_calc and hasattr(v_calc, "get_diag") else None
		a_d = a_calc.get_diag() if a_calc and hasattr(a_calc, "get_diag") else None
		m_d = m_calc.get_diag() if m_calc and hasattr(m_calc, "get_diag") else None
		snr_pct = self._state.get("last_snr", 0)
		agc_pct = self._state.get("last_agc", 0)
		txt = format_diagnostics(
			self._meta["name"],
			self._meta["ref"],
			v_d,
			a_d,
			m_d,
			snr_pct,
			agc_pct,
			CFG.calc_mode.value,
		)
		ok, _ = write_debug_log(txt)
		suffix = f"\n\n{tr('diag_saved')}" if ok else ""
		self.session.open(MessageBox, txt + suffix, MessageBox.TYPE_INFO)

	def toggleCsvLog(self):
		CFG.csv_logging.value = not CFG.csv_logging.value
		CFG.csv_logging.save()
		configfile.save()
		msg = tr("csv_on") if CFG.csv_logging.value else tr("csv_off")
		self.session.open(MessageBox, msg, MessageBox.TYPE_INFO, timeout=4)

	def _show_about(self):
		if CFG.ui_lang.value == "pl":
			msg = (
				f"BitratePro v{__version__} • {__author__}\n"
				"----------------------------------------\n"
				"Analizator przepływności DVB i IPTV w czasie rzeczywistym\n"
				"• Wideo / audio / łącznie: aktualna, min., maks., średnia\n"
				"• Awaryjny pomiar wielu PID (DMX_ADD_PID)\n"
				"• Ścieżki audio, diagnostyka, CSV i motywy\n"
				"• Widok pełny, średni i Mini OSD\n"
				"• GitHub: github.com/andrejicd/BitratePro"
			)
			self.session.open(MessageBox, msg, MessageBox.TYPE_INFO)
			return
		msg = (
			f"BitratePro v{__version__} by {__author__}\n"
			"----------------------------------------\n"
			"Real-time DVB TS-Demux & IPTV Stream Analyzer\n"
			"• Video / Audio / Total Cur, Min, Max & Avg\n"
			"• Single-FD Multi-PID (DMX_ADD_PID) fallback\n"
			"• Audio tracks, Diagnostics, CSV log & Themes\n"
			"• Full Dashboard, Medium Table & Mini OSD\n"
			"• GitHub: github.com/andrejicd/BitratePro"
		)
		self.session.open(MessageBox, msg, MessageBox.TYPE_INFO)

	def showTechDetails(self):
		vstat, astat = self._stats["video"], self._stats["audio"]
		dur = format_duration(monotonic() - self._stats["start_ts"])
		mb = self._stats["bytes_accum"] / (1024.0 * 1024.0)
		msg = (
			f"{self._meta['name']}  ({self._meta['provider']})\n"
			f"Format: {self._meta['res_codec']}\n"
			f"{self._meta['pids']}\n"
			f"Status: {self._meta['ca']}  |  Engine: {self._state['engine']}\n\n"
			f"Video: {format_rate(vstat.cur)} (Min: {vstat.min_val or '-'} / Max: {vstat.max_val or '-'} / Avg: {vstat.avg or '-'})\n"
			f"Audio: {format_rate(astat.cur)} (Min: {astat.min_val or '-'} / Max: {astat.max_val or '-'} / Avg: {astat.avg or '-'})\n"
			f"{tr('peak')}: {format_rate(self._stats['peak_total'])}  |  {tr('data')}: {mb:.2f} MB  |  {tr('time')}: {dur}\n"
			f"Ref: {self._meta['ref']}"
		)
		if CFG.ui_lang.value == "pl":
			msg = (
				f"{self._meta['name']}  ({self._meta['provider']})\n"
				f"Format: {self._meta['res_codec']}\n"
				f"{self._meta['pids']}\n"
				f"Status: {self._meta['ca']}  |  Silnik: {self._state['engine']}\n\n"
				f"Wideo: {format_rate(vstat.cur)} (Min: {vstat.min_val if vstat.min_val is not None else '-'} / Maks: {vstat.max_val if vstat.max_val is not None else '-'} / Śr.: {vstat.avg if vstat.avg is not None else '-'})\n"
				f"Audio: {format_rate(astat.cur)} (Min: {astat.min_val if astat.min_val is not None else '-'} / Maks: {astat.max_val if astat.max_val is not None else '-'} / Śr.: {astat.avg if astat.avg is not None else '-'})\n"
				f"{tr('peak')}: {format_rate(self._stats['peak_total'])}  |  {tr('data')}: {mb:.2f} MB  |  {tr('time')}: {dur}\n"
				f"Identyfikator: {self._meta['ref']}"
			)
		self.session.open(MessageBox, msg, MessageBox.TYPE_INFO)

	def exportReport(self):
		vstat, astat = self._stats["video"], self._stats["audio"]
		dur = format_duration(monotonic() - self._stats["start_ts"])
		mb = self._stats["bytes_accum"] / (1024.0 * 1024.0)
		report = (
			f"=== BitratePro v{__version__} by {__author__} Report ===\n"
			f"Timestamp : {strftime('%Y-%m-%d %H:%M:%S')}\n"
			f"Channel   : {self._meta['name']} ({self._meta['provider']})\n"
			f"Reference : {self._meta['ref']}\n"
			f"Format    : {self._meta['res_codec']}\n"
			f"PIDs      : {self._meta['pids']}\n"
			f"Access    : {self._meta['ca']}\n"
			f"Engine    : {self._state['engine']}\n"
			f"Duration  : {dur} ({mb:.2f} MB measured)\n"
			"----------------------------------------------\n"
			f"Video Cur/Min/Max/Avg (kbit/s): {vstat.cur} / {vstat.min_val} / {vstat.max_val} / {vstat.avg}\n"
			f"Audio Cur/Min/Max/Avg (kbit/s): {astat.cur} / {astat.min_val} / {astat.max_val} / {astat.avg}\n"
			f"Peak Total Bitrate            : {format_rate(self._stats['peak_total'])}\n"
		)
		if CFG.ui_lang.value == "pl":
			report = (
				f"=== Raport BitratePro v{__version__} • {__author__} ===\n"
				f"Data i czas : {strftime('%Y-%m-%d %H:%M:%S')}\n"
				f"Kanał       : {self._meta['name']} ({self._meta['provider']})\n"
				f"Identyfikator: {self._meta['ref']}\n"
				f"Format      : {self._meta['res_codec']}\n"
				f"PID         : {self._meta['pids']}\n"
				f"Dostęp      : {self._meta['ca']}\n"
				f"Silnik       : {self._state['engine']}\n"
				f"Czas pomiaru : {dur} ({mb:.2f} MB danych)\n"
				"----------------------------------------------\n"
				f"Wideo akt./min./maks./śr. (kbit/s): {vstat.cur} / {vstat.min_val} / {vstat.max_val} / {vstat.avg}\n"
				f"Audio akt./min./maks./śr. (kbit/s): {astat.cur} / {astat.min_val} / {astat.max_val} / {astat.avg}\n"
				f"Szczytowa łączna przepływność: {format_rate(self._stats['peak_total'])}\n"
			)
		try:
			with open("/tmp/bitratepro_report.txt", "w", encoding="utf-8") as rep_file:
				rep_file.write(report)
			self.session.open(MessageBox, tr("saved_report"), MessageBox.TYPE_INFO, timeout=4)
		except OSError as exc:
			self.session.open(MessageBox, tr("err_report") + str(exc), MessageBox.TYPE_ERROR, timeout=5)

	def zapUp(self):
		if InfoBar and InfoBar.instance and hasattr(InfoBar.instance, "zapUp"):
			InfoBar.instance.zapUp()

	def zapDown(self):
		if InfoBar and InfoBar.instance and hasattr(InfoBar.instance, "zapDown"):
			InfoBar.instance.zapDown()

	def _on_service_event(self):
		self._start_monitoring(force_reset=False)

	def _on_service_stopped(self):
		self._stop_calculators()
		self._state["stream_key"] = None
		if self._state["view_mode"] != "compact":
			self["stream_info"].setText(tr("stopped"))

	def _read_audio_codec(self, service):
		audio = service.audioTracks() if hasattr(service, "audioTracks") else None
		if not audio:
			return None
		idx = audio.getCurrentTrack()
		if idx is None or idx < 0 or idx >= audio.getNumberOfTracks():
			return None
		t_info = audio.getTrackInfo(idx)
		desc = t_info.getDescription() if t_info else ""
		return desc.strip() or None

	def _format_video_audio_spec(self, service, s_info):
		parts = []
		if s_info:
			width = s_info.getInfo(iServiceInformation.sVideoWidth)
			height = s_info.getInfo(iServiceInformation.sVideoHeight)
			if width > 0 and height > 0:
				prog = s_info.getInfo(iServiceInformation.sProgressive)
				scan = "p" if prog == 1 else ("i" if prog == 0 else "")
				fps_r = s_info.getInfo(iServiceInformation.sFrameRate)
				fps = f"{(fps_r + 500) // 1000}" if fps_r and fps_r > 0 else ""
				parts.append(f"{width}x{height}{scan}{fps}")
			vcodec = VIDEO_CODECS.get(s_info.getInfo(iServiceInformation.sVideoType))
			acodec = self._read_audio_codec(service)
			codecs = " / ".join(c for c in (vcodec, acodec) if c)
			if codecs:
				parts.append(codecs)
		return "  •  ".join(parts)

	@staticmethod
	def _get_extra_ts_pids(service, s_info, vpid):
		pcr = s_info.getInfo(iServiceInformation.sPCRPID) if (s_info and hasattr(iServiceInformation, "sPCRPID")) else -1
		txt = s_info.getInfo(iServiceInformation.sTXTPID) if (s_info and hasattr(iServiceInformation, "sTXTPID")) else -1
		sub_pids = []
		try:
			sub = service.subtitle() if (service and hasattr(service, "subtitle")) else None
			slist = sub.getSubtitleList() if (sub and hasattr(sub, "getSubtitleList")) else []
			for item in slist or []:
				if isinstance(item, (list, tuple)) and len(item) >= 2:
					sp = int(item[1])
					if 0 < sp < MAX_VALID_PID and sp not in sub_pids:
						sub_pids.append(sp)
		except (AttributeError, RuntimeError, TypeError, ValueError):
			pass
		return pcr, txt, sub_pids

	def _format_ts_panel(self, pids, extra, rates=None):
		vp = f"{pids[0]} (0x{pids[0]:04X})" if 0 < pids[0] < MAX_VALID_PID else "N/A"
		ap = f"{pids[1]} (0x{pids[1]:04X})" if 0 < pids[1] < MAX_VALID_PID else "N/A"
		lines = [f"VPID: {vp}", f"APID: {ap}"]
		pcr, txt, subs = extra
		rates = rates or {}
		if 0 < pcr < MAX_VALID_PID:
			if pcr == pids[0]:
				lines.append(f"PCR: {pcr} (shared)")
			else:
				r = rates.get(pcr)
				lines.append(f"PCR: {pcr}" + (f"  •  {r} kbit/s" if r is not None else ""))
		if 0 < txt < MAX_VALID_PID:
			r = rates.get(txt)
			lines.append(f"TTX: {txt}" + (f"  •  {r} kbit/s" if r is not None else ""))
		if len(subs) <= 4:
			for idx, sp in enumerate(subs):
				r = rates.get(sp)
				lines.append(f"SUB{idx + 1}: {sp}" + (f"  •  {r} kbit/s" if r is not None else ""))
		else:
			items = []
			for idx, sp in enumerate(subs):
				r = rates.get(sp)
				items.append(f"S{idx + 1}:{sp}({r}k)" if r is not None else f"S{idx + 1}:{sp}")
			for i in range(0, len(items), 2):
				lines.append("  •  ".join(items[i:i + 2]))
		return "\n".join(lines)

	@staticmethod
	def _format_ca_and_pids(s_info, pids):
		vp = f"{pids[0]} (0x{pids[0]:04X})" if 0 < pids[0] < MAX_VALID_PID else "N/A"
		ap = f"{pids[1]} (0x{pids[1]:04X})" if 0 < pids[1] < MAX_VALID_PID else "N/A"
		is_crypt = False
		caids = []
		if s_info:
			if hasattr(iServiceInformation, "sIsCrypted"):
				is_crypt = s_info.getInfo(iServiceInformation.sIsCrypted) == 1
			elif hasattr(s_info, "getIsCrypted"):
				is_crypt = bool(s_info.getIsCrypted())
			if is_crypt and hasattr(iServiceInformation, "sCAIDs"):
				raw_ca = s_info.getInfoObject(iServiceInformation.sCAIDs)
				if isinstance(raw_ca, (list, tuple)):
					caids = raw_ca
		ca_desc = describe_caids(caids)
		ca_txt = f"{tr('crypted')} ({ca_desc})" if ca_desc else (tr("crypted") if is_crypt else tr("fta"))
		return f"VPID: {vp}\nAPID: {ap}", ca_txt

	def _collect_metadata(self, ref, service, s_info, pids, dvbnamespace, is_url):
		prov = s_info.getInfoString(iServiceInformation.sProvider) if s_info else ""
		path = ref.getPath() or ""
		if is_stream_relay_path(path):
			r_ns = extract_relay_namespace(path)
			orb = f"{format_orbital(r_ns)} • Relay" if r_ns > 0 else "StreamRelay"
		else:
			orb = "IPTV" if is_url else format_orbital(dvbnamespace)
		spec = self._format_video_audio_spec(service, s_info)
		_, ca_txt = self._format_ca_and_pids(s_info, pids)
		extra = self._get_extra_ts_pids(service, s_info, pids[0])
		self._state["extra_pids"] = (pids, extra)
		pids_txt = self._format_ts_panel(pids, extra, self._state.get("extra_rates"))
		self._meta.update(
			{
				"name": s_info.getName() if s_info else ("Nieznany" if CFG.ui_lang.value == "pl" else "Unknown"),
				"provider": f"{orb}  •  {prov}" if prov else orb,
				"res_codec": spec or (("Strumień IPTV" if is_url else "Strumień DVB") if CFG.ui_lang.value == "pl" else ("IPTV Stream" if is_url else "DVB Stream")),
				"pids": pids_txt,
				"ca": ca_txt,
				"ref": ref.toString(),
			}
		)

	def _apply_metadata_to_widgets(self):
		if self._state["view_mode"] == "compact":
			return
		self["ch_name"].setText(self._meta["name"])
		if self._state["view_mode"] == "medium":
			short_spec = self._meta["res_codec"].replace(" / AVC", "").replace(" / HEVC", "").replace("  •  ", " ")
			self["stream_info"].setText(short_spec)
			return
		self["stream_info"].setText(self._meta["res_codec"])
		self["ch_provider"].setText(self._meta["provider"])
		self["ch_pids"].setText(self._meta["pids"])
		self["ca_badge"].setText(self._meta["ca"])
		self["engine_badge"].setText(f"[{self._state['engine']}]")
		picon_path = find_picon_path(self._meta["ref"])
		if picon_path and self["picon"].instance:
			self["picon"].instance.setPixmap(LoadPixmap(picon_path))
			self["picon"].show()
		elif self["picon"].instance:
			self["picon"].hide()

	@staticmethod
	def _scale_fe_pct(raw):
		if raw is None or raw <= 0:
			return 0
		if raw <= 100:
			return int(raw)
		return min(100, max(0, (int(raw) * 100) // 65536))

	def _refresh_signal(self):
		if self._state["view_mode"] in ("compact", "medium"):
			return
		service = self.session.nav.getCurrentService()
		fe_info = service.frontendInfo() if (service and hasattr(service, "frontendInfo")) else None
		snr_pct = agc_pct = 0
		has_agc = False
		if fe_info:
			snr_raw = fe_info.getFrontendInfo(iFrontendInformation.signalQuality)
			agc_raw = fe_info.getFrontendInfo(iFrontendInformation.signalPower)
			if not snr_raw or snr_raw <= 0 or not agc_raw or agc_raw <= 0:
				for fn_name in ("getAll", "getFrontendStatus"):
					if not hasattr(fe_info, fn_name):
						continue
					try:
						status = (fe_info.getAll(False) if fn_name == "getAll" else fe_info.getFrontendStatus()) or {}
						if not snr_raw or snr_raw <= 0:
							snr_raw = status.get("tuner_signal_quality", 0)
						if not agc_raw or agc_raw <= 0:
							agc_raw = status.get("tuner_signal_power", 0)
					except Exception:
						pass
					if snr_raw and snr_raw > 0 and agc_raw and agc_raw > 0:
						break
			snr_pct = self._scale_fe_pct(snr_raw)
			if agc_raw and agc_raw > 0:
				agc_pct = self._scale_fe_pct(agc_raw)
				has_agc = True
		self._state["last_snr"] = snr_pct
		self._state["last_agc"] = agc_pct if has_agc else None
		self["snr_label"].setText(f"SNR: {snr_pct}%")
		snr_warn = int(CFG.low_snr_warn.value or 0)
		self._set_widget_color("snr_label", "#00ff5f56" if (snr_warn > 0 and 0 < snr_pct < snr_warn) else "#00e0e8f0")
		self["snr_bar"].setValue(snr_pct)
		if has_agc or snr_pct == 0:
			self["agc_label"].setText(f"AGC: {agc_pct}%")
		else:
			self["agc_label"].setText("AGC: N/A")
		self["agc_bar"].setValue(agc_pct)

	def _spawn_pid_calc(self, pid, dvb_ids, buf_size, callback):
		if not (0 < pid < MAX_VALID_PID):
			return None
		interval = int(CFG.refresh_ms.value)
		cmode = CFG.calc_mode.value
		dvbnamespace, tsid, onid = dvb_ids
		payload_only = cmode == "ts_payload"
		calc = PyBitrateCalculator(pid, dvbnamespace, tsid, onid, interval, buf_size, payload_only=payload_only)
		if calc.active:
			calc.callback.append(callback)
			self._state["engine"] = "DVB ES-PAYLOAD" if payload_only else "DVB TS-RAW"
			return calc
		calc.stop()
		return None

	def _start_net_monitor(self):
		if self._timers["active"]:
			return
		self._timers["rx"] = read_net_rx_bytes(loopback_only=bool(self._state.get("is_relay")))
		self._timers["ts"] = monotonic()
		if self._timers["rx"] is not None:
			self._timers["active"] = True
			self._state["engine"] = "RELAY NET-LO" if self._state.get("is_relay") else "IPTV NET-RX"
			self._timers["net"].start(int(CFG.refresh_ms.value), False)

	def _start_monitoring(self, force_reset=False):
		ref = self.session.nav.getCurrentlyPlayingServiceReference()
		service = self.session.nav.getCurrentService()
		if not ref or not service:
			self._stop_calculators()
			self._state["stream_key"] = None
			if self._state["view_mode"] != "compact":
				self["ch_name"].setText(tr("no_service"))
			self._refresh_labels()
			return

		s_info = service.info()
		pids = (
			s_info.getInfo(iServiceInformation.sVideoPID) if s_info else -1,
			s_info.getInfo(iServiceInformation.sAudioPID) if s_info else -1,
		)
		path = ref.getPath() or ""
		is_relay = is_stream_relay_path(path)
		is_url = "://" in path
		is_iptv = (CFG.calc_mode.value == "net_only") or (is_url and not is_relay)
		self._state["is_relay"] = is_relay
		dvb_ids = (-1, -1, -1) if (path and not is_relay) else (ref.getData(4), ref.getData(2), ref.getData(3))

		self._collect_metadata(ref, service, s_info, pids, dvb_ids[0], is_url and not is_relay)
		new_key = (ref.toString(), pids, CFG.refresh_ms.value, CFG.calc_mode.value)
		if not force_reset and new_key == self._state["stream_key"]:
			if not is_iptv and self._state["view_mode"] == "dashboard" and not self._state["overlay"]:
				self._ensure_extra_ts_calc(pids)
			self._apply_metadata_to_widgets()
			self._refresh_labels()
			return

		prev_ref = self._state["stream_key"][0] if self._state["stream_key"] else None
		self._stop_calculators()
		self._state["stream_key"] = new_key
		self._state["is_iptv"] = is_iptv
		if force_reset or (prev_ref is not None and prev_ref != ref.toString()):
			self._stats.update(self._new_stats_dict())

		vcalc = None if is_iptv else self._spawn_pid_calc(pids[0], dvb_ids, VIDEO_BUFFER_SIZE, self.getVideoBitrateData)
		acalc = None if is_iptv else self._spawn_pid_calc(pids[1], dvb_ids, AUDIO_BUFFER_SIZE, self.getAudioBitrateData)
		self._state["video_calc"], self._state["audio_calc"] = vcalc, acalc
		self._state["extra_rates"] = {}
		if not is_iptv and self._state["view_mode"] == "dashboard" and not self._state["overlay"]:
			self._ensure_extra_ts_calc(pids)
		if is_iptv or (vcalc is None and acalc is None):
			self._start_net_monitor()

		self._apply_metadata_to_widgets()
		self._refresh_labels()

	def _poll_network_bitrate(self):
		rx_now, ts_now = read_net_rx_bytes(loopback_only=bool(self._state.get("is_relay"))), monotonic()
		rx_prev, ts_prev = self._timers["rx"], self._timers["ts"]
		self._timers["rx"], self._timers["ts"] = rx_now, ts_now
		if rx_now is None or rx_prev is None or ts_prev is None:
			return
		dt = ts_now - ts_prev
		if dt > 0 and rx_now >= rx_prev:
			kbps = int(round(((rx_now - rx_prev) * 8.0) / (dt * 1000.0)))
			self._stats["net"].update(kbps, smooth=CFG.smoothing.value)
			self._record_total_sample(kbps)
			self._refresh_labels()

	def _set_widget_color(self, name, hex_color):
		if _parse_color is None:
			return
		cache = self._state.setdefault("colors", {})
		if cache.get(name) == hex_color:
			return
		try:
			w = self[name]
			if w and w.instance:
				w.instance.setForegroundColor(_parse_color(hex_color))
				cache[name] = hex_color
		except Exception:
			pass

	def _update_medium_sparkline(self):
		geom = self._state.get("med_geom")
		if geom is None:
			desktop = getDesktop(0)
			dw = desktop.size().width() if desktop else 1920
			dh = desktop.size().height() if desktop else 1080
			m = _medium_metrics(
				dw, dh, CFG.osd_position.value,
				overlay=self._state["overlay"],
				custom_pos=(CFG.med_x.value, CFG.med_y.value),
			)
			spk_gap = max(2, int(round(m["in_w"] / 16.0)))
			geom = (m["pad"], spk_gap, max(4, spk_gap - 3), m["y_spk"] + m["spk_h"], m["spk_h"])
			self._state["med_geom"] = geom
		hist = self._stats["history"][-16:]
		hi = max(hist) if hist else 1
		padded = ([0] * max(0, 16 - len(hist)) + hist)[-16:]
		base_y = geom[3]
		for idx, val in enumerate(padded):
			w = self[f"mbar_{idx}"]
			if not w or not w.instance:
				continue
			if val <= 0 or hi <= 0:
				w.hide()
			else:
				bh = max(3, int(round((val / hi) * geom[4])))
				w.instance.move(ePoint(geom[0] + idx * geom[1], base_y - bh))
				w.instance.resize(eSize(geom[2], bh))
				w.show()

	def _record_total_sample(self, total_kbps):
		now = monotonic()
		dt = max(0.0, min(5.0, now - self._stats["last_sample_ts"]))
		self._stats["last_sample_ts"] = now
		if total_kbps > 0:
			self._stats["peak_total"] = max(self._stats["peak_total"], total_kbps)
			self._stats["bytes_accum"] += (total_kbps * 1000.0 / 8.0) * dt
			hist = self._stats["history"]
			hist.append(total_kbps)
			if len(hist) > 20:
				del hist[:-20]
			if CFG.csv_logging.value:
				key_pids = self._state["stream_key"][1] if self._state.get("stream_key") else (-1, -1)
				append_csv_row(
					self._meta.get("name", ""),
					key_pids[0],
					key_pids[1],
					self._stats["video"].cur,
					self._stats["audio"].cur,
					total_kbps,
					self._state.get("last_snr"),
					self._state.get("last_agc"),
				)

	def _update_histogram_bars(self):
		hist = self._stats["history"]
		geom = (604, 18, 14, 696, 22) if self._state["is_fhd"] else (428, 13, 10, 520, 16)
		hi = max(hist) if hist else 1
		padded = ([0] * max(0, 20 - len(hist)) + hist)[-20:]
		for idx, val in enumerate(padded):
			widget = self[f"hbar_{idx}"]
			if not widget.instance:
				continue
			if val <= 0 or hi <= 0:
				widget.hide()
			else:
				bar_h = max(3, int(round((val / hi) * geom[4])))
				widget.instance.move(ePoint(geom[0] + idx * geom[1], geom[3] - bar_h))
				widget.instance.resize(eSize(geom[2], bar_h))
				widget.show()
		recent = "  •  ".join(str(x) for x in hist[-7:]) if hist else "---"
		self["history_label"].setText(tr("history"))
		self["history_text"].setText(f"{tr('recent')}:  {recent}")

	def _set_medium_row(self, pref, label, stat, empty_txt):
		self[f"{pref}_lbl"].setText(label)
		self[f"{pref}_cur"].setText(str(stat.cur) if stat.cur is not None else empty_txt)
		self[f"{pref}_min"].setText(str(stat.min_val) if stat.min_val is not None else "-")
		self[f"{pref}_max"].setText(str(stat.max_val) if stat.max_val is not None else "-")
		self[f"{pref}_avg"].setText(str(stat.avg) if stat.avg is not None else "-")

	def _refresh_medium_labels(self, pstat, astat, total_kbps, is_net):
		self._set_medium_row("mv", ("Strumień" if CFG.ui_lang.value == "pl" else "Strim") if is_net else "Video", pstat, "---")
		self._set_medium_row("ma", "Audio", astat, "N/A")
		dur = format_duration(monotonic() - self._stats["start_ts"])
		tot_txt = format_rate(total_kbps) if total_kbps is not None else "---"
		lbl = "Ukupno" if CFG.ui_lang.value == "sr" else ("Łącznie" if CFG.ui_lang.value == "pl" else "Total")
		tot_short = f"{total_kbps} kbit/s ({total_kbps / 1000.0:.2f} M)" if total_kbps is not None else "---"
		self["total_live"].setText(f"{lbl}: {tot_short}  •  {dur}")
		v_warn = int(CFG.low_video_warn.value or 0)
		accent = get_theme_colors()[0]
		self._set_widget_color("mv_cur", "#00ff5f56" if (v_warn > 0 and pstat.cur is not None and 0 < pstat.cur < v_warn) else accent)
		self._update_medium_sparkline()

	def _refresh_mini_labels(self, pstat, astat, total_kbps, is_net):
		self["mini_v_lbl"].setText(("Strumień" if CFG.ui_lang.value == "pl" else "Strim") if is_net else "Video")
		self["mini_v_val"].setText(format_rate(pstat.cur, short=True) if pstat.cur is not None else "---")
		self["mini_a_val"].setText(format_rate(astat.cur, short=True) if astat.cur is not None else "N/A")
		tot_txt = f"{total_kbps / 1000.0:.2f} Mbit/s" if total_kbps is not None else "---"
		self["mini_t_val"].setText(tot_txt)
		v_warn = int(CFG.low_video_warn.value or 0)
		self._set_widget_color("mini_v_val", "#00ff5f56" if (v_warn > 0 and pstat.cur is not None and 0 < pstat.cur < v_warn) else "#00ffffff")

	def _refresh_labels(self):
		vstat, astat, nstat = self._stats["video"], self._stats["audio"], self._stats["net"]
		is_net = self._timers["active"] and vstat.cur is None and astat.cur is None
		pstat = nstat if is_net else vstat

		total_kbps = None
		if is_net and nstat.cur is not None:
			total_kbps = nstat.cur
		elif vstat.cur is not None or astat.cur is not None:
			total_kbps = (vstat.cur or 0) + (astat.cur or 0)

		v_pct = min(100, int(((pstat.cur or 0) * 100) / max(1, int(CFG.video_max_mbps.value) * 1000)))
		self["video_bar"].setValue(v_pct)

		if self._state["view_mode"] == "compact":
			self._refresh_mini_labels(pstat, astat, total_kbps, is_net)
			return
		if self._state["view_mode"] == "medium":
			self._refresh_medium_labels(pstat, astat, total_kbps, is_net)
			return

		self["video_caption"].setText(tr("stream_cap") if is_net else tr("video_cap"))
		self["video_live"].setText(format_rate(pstat.cur) if pstat.cur is not None else tr("waiting"))
		v_warn = int(CFG.low_video_warn.value or 0)
		self._set_widget_color("video_live", "#00ff5f56" if (v_warn > 0 and pstat.cur is not None and 0 < pstat.cur < v_warn) else "#00ffffff")
		self["video_stats"].setText(
			f"{tr('min')}: {format_rate(pstat.min_val, True)}    |    "
			f"{tr('max')}: {format_rate(pstat.max_val, True)}    |    "
			f"{tr('avg')}: {format_rate(pstat.avg, True)}"
		)

		has_aud = self._state["audio_calc"] is not None or astat.cur is not None
		self["audio_live"].setText(format_rate(astat.cur) if astat.cur is not None else (tr("waiting") if has_aud else "N/A"))
		self["audio_bar"].setValue(min(100, int(((astat.cur or 0) * 100) / 1536)))
		self["audio_stats"].setText(
			f"{tr('min')}: {format_rate(astat.min_val, True)}    |    "
			f"{tr('max')}: {format_rate(astat.max_val, True)}    |    "
			f"{tr('avg')}: {format_rate(astat.avg, True)}"
		)

		self["total_live"].setText(format_rate(total_kbps) if total_kbps is not None else "---")
		mb = self._stats["bytes_accum"] / (1024.0 * 1024.0)
		dur = format_duration(monotonic() - self._stats["start_ts"])
		self["session_stats"].setText(
			f"{tr('peak')}: {format_rate(self._stats['peak_total'], True)}    •    "
			f"{tr('data')}: {mb:.2f} MB    •    {tr('time')}: {dur}"
		)
		self._update_histogram_bars()

	def _try_start_multi_pid(self):
		if self._state.get("multi_calc") is not None:
			return
		key = self._state.get("stream_key")
		if not key:
			return
		vpid, apid = key[1]
		if not (0 < vpid < MAX_VALID_PID and 0 < apid < MAX_VALID_PID):
			return
		payload_only = CFG.calc_mode.value == "ts_payload"
		mcalc = PyMultiPidCalculator([vpid, apid], int(CFG.refresh_ms.value), 524288, payload_only=payload_only)
		if mcalc.active:
			mcalc.callback.append(self._on_multi_pid_data)
			self._state["multi_calc"] = mcalc
			self._state["engine"] = "DVB MULTI-TS"
			if self._state["view_mode"] == "dashboard":
				self["engine_badge"].setText("[DVB MULTI-TS]")
		else:
			mcalc.stop()

	def _ensure_extra_ts_calc(self, pids):
		pcr, txt, subs = self._state.get("extra_pids", (pids, (-1, -1, [])))[1]
		ex_list = []
		if 0 < pcr < MAX_VALID_PID and pcr != pids[0]:
			ex_list.append(pcr)
		if 0 < txt < MAX_VALID_PID and txt not in ex_list:
			ex_list.append(txt)
		for sp in subs:
			if 0 < sp < MAX_VALID_PID and sp not in ex_list:
				ex_list.append(sp)
		ex_key = tuple(ex_list)
		if not ex_list or ex_key == self._state.get("extra_key"):
			return
		old_calc = self._state.get("extra_ts_calc")
		if old_calc is not None:
			old_calc.stop()
			self._state["extra_ts_calc"] = None
		self._state["extra_key"] = ex_key
		ex_calc = PyMultiPidCalculator(ex_list, int(CFG.refresh_ms.value), 262144, payload_only=True)
		if ex_calc.active:
			ex_calc.callback.append(self._on_extra_ts_data)
			self._state["extra_ts_calc"] = ex_calc
		else:
			ex_calc.stop()

	def _on_extra_ts_data(self, rates, status):
		if not status or not isinstance(rates, dict):
			return
		if self._state["view_mode"] != "dashboard":
			return
		self._state["extra_rates"] = rates
		ep = self._state.get("extra_pids")
		if ep:
			self._meta["pids"] = self._format_ts_panel(ep[0], ep[1], rates)
			self["ch_pids"].setText(self._meta["pids"])

	def _on_multi_pid_data(self, rates, status):
		if not status or not isinstance(rates, dict):
			return
		key = self._state.get("stream_key")
		if not key:
			return
		_, apid = key[1]
		if apid in rates and rates[apid] > 0:
			self._stats["audio"].update(rates[apid], smooth=CFG.smoothing.value)
			self._refresh_labels()

	def getVideoBitrateData(self, value, status):
		if status:
			self._stats["video"].update(value, smooth=CFG.smoothing.value)
			self._record_total_sample((self._stats["video"].cur or 0) + (self._stats["audio"].cur or 0))
		else:
			calc = self._state.get("video_calc")
			if calc is not None and hasattr(calc, "stop"):
				calc.stop()
			self._state["video_calc"] = None
		self._refresh_labels()

	def getAudioBitrateData(self, value, status):
		if status:
			if value == 0 and (self._stats["audio"].cur or 0) == 0 and (self._stats["video"].cur or 0) > 0:
				self._try_start_multi_pid()
			self._stats["audio"].update(value, smooth=CFG.smoothing.value)
			if self._state.get("video_calc") is None:
				self._record_total_sample(self._stats["audio"].cur or 0)
		else:
			calc = self._state.get("audio_calc")
			if calc is not None and hasattr(calc, "stop"):
				calc.stop()
			self._state["audio_calc"] = None
		self._refresh_labels()



def _launch_viewer(session, view_mode=None, shared_session=None):
	def _on_viewer_closed(next_mode=None, next_shared=None):
		if next_mode:
			_launch_viewer(session, view_mode=next_mode, shared_session=next_shared)

	session.openWithCallback(_on_viewer_closed, BitrateProScreen, view_mode=view_mode, shared_session=shared_session)


def main(session, **kwargs):
	if AutoShowManager.instance is not None:
		AutoShowManager.instance.remove()
	_launch_viewer(session)


def autostart(reason, **kwargs):
	if reason == 0 and "session" in kwargs and AutoShowManager.instance is None:
		AutoShowManager(kwargs["session"], BitrateProScreen)


def Plugins(**kwargs):
	where_list = [PluginDescriptor.WHERE_PLUGINMENU]
	if CFG.show_in_extensions.value:
		where_list.append(PluginDescriptor.WHERE_EXTENSIONSMENU)
	return [
		PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=autostart),
		PluginDescriptor(
			name="BitratePro",
			description="Analizator przepływności wideo, audio i IPTV" if CFG.ui_lang.value == "pl" else "Analizator video, audio i mrežnog protoka sa menijem i podešavanjima",
			where=where_list,
			icon="plugin.png",
			fnc=main,
		)
	]

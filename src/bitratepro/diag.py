import os
import time
from . import __author__, __version__

DEBUG_LOG_PATH = "/tmp/bitratepro_debug.log"
CSV_LOG_PATH = "/tmp/bitratepro_log.csv"


def _fmt_diag_entry(label, entry):
	if not entry:
		return f"{label}: inactive"
	err = f" | err={entry['error']}" if entry.get("error") else ""
	pid_info = f"PID={entry['pid']}" if "pid" in entry else f"PIDs={entry.get('pids', [])}"
	return (
		f"{label}: {entry.get('dev', '-')} | {entry.get('mode', '-')} | "
		f"{pid_info} | buf={entry.get('buf_size', 0)} | data={entry.get('got_data', False)} | "
		f"scale={entry.get('scale', 1.0)}{err}"
	)


def format_diagnostics(channel_name, svc_ref, v_diag, a_diag, m_diag, snr_pct, agc_pct, calc_mode):
	ts = time.strftime("%Y-%m-%d %H:%M:%S")
	try:
		import glob
		devs = sorted(glob.glob("/dev/dvb/adapter*/demux*"))
	except OSError:
		devs = []
	lines = [
		f"BitratePro v{__version__} by {__author__}",
		f"Time: {ts}",
		f"Channel: {channel_name}",
		f"Ref: {svc_ref}",
		f"Calc mode: {calc_mode}",
		f"SNR: {snr_pct}% | AGC: {agc_pct}%",
		"",
		_fmt_diag_entry("Video Demux", v_diag),
		_fmt_diag_entry("Audio Demux", a_diag),
		_fmt_diag_entry("Multi-PID TS", m_diag),
		"",
		f"Detected demux devices ({len(devs)}):",
		", ".join(devs) if devs else "None",
	]
	return "\n".join(lines)


def write_debug_log(text):
	try:
		with open(DEBUG_LOG_PATH, "w", encoding="utf-8") as fh:
			fh.write(text + "\n")
		return True, ""
	except OSError as exc:
		return False, str(exc)


def append_csv_row(channel_name, vpid, apid, v_kbps, a_kbps, total_kbps, snr_pct, agc_pct):
	try:
		need_hdr = (not os.path.exists(CSV_LOG_PATH)) or os.path.getsize(CSV_LOG_PATH) == 0
		safe_name = (channel_name or "").replace(",", " ").replace("\n", " ").strip()
		ts = time.strftime("%Y-%m-%d %H:%M:%S")
		with open(CSV_LOG_PATH, "a", encoding="utf-8") as fh:
			if need_hdr:
				fh.write(f"# BitratePro v{__version__} by {__author__}\n")
				fh.write("timestamp,channel,vpid,apid,video_kbps,audio_kbps,total_kbps,snr_pct,agc_pct\n")
			fh.write(
				f"{ts},{safe_name},{vpid if vpid is not None else ''},{apid if apid is not None else ''},"
				f"{v_kbps if v_kbps is not None else ''},{a_kbps if a_kbps is not None else ''},"
				f"{total_kbps if total_kbps is not None else ''},{snr_pct if snr_pct is not None else ''},"
				f"{agc_pct if agc_pct is not None else ''}\n"
			)
		return True
	except OSError:
		return False


def list_audio_tracks(service):
	tracks = []
	if service is None or not hasattr(service, "audioTracks"):
		return tracks
	try:
		audio = service.audioTracks()
		if not audio:
			return tracks
		cnt = audio.getNumberOfTracks()
		cur = audio.getCurrentTrack()
		for idx in range(cnt):
			info = audio.getTrackInfo(idx)
			desc = info.getDescription() or "Unknown"
			lang = info.getLanguage() or ""
			pid = info.getPID()
			active = (idx == cur)
			tracks.append({
				"index": idx,
				"pid": pid,
				"desc": desc,
				"lang": lang,
				"active": active,
			})
	except (AttributeError, RuntimeError, TypeError, ValueError):
		pass
	return tracks

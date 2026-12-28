import json
import os
import threading
import time
import urllib.error
import urllib.request

from enigma import eTimer
from Components.Console import Console
from Screens.MessageBox import MessageBox
from Screens.Standby import TryQuitMainloop

from . import __version__
from .i18n import CFG, tr

GITHUB_API_LATEST = "https://api.github.com/repos/andrejicd/BitratePro/releases/latest"
UPDATE_IPK_PATH = "/tmp/bitratepro_update.ipk"
AUTO_CHECK_STAMP = "/tmp/.bitratepro_upd_chk"
AUTO_CHECK_INTERVAL = 86400
_CHECK_STATE = {"done_auto": False, "busy": False}


def _parse_version(ver_str):
	cleaned = "".join(ch for ch in (ver_str or "") if ch.isdigit() or ch == ".")
	parts = []
	for token in cleaned.split("."):
		if token:
			parts.append(int(token))
	return tuple(parts) if parts else (0,)


def _is_newer(remote_ver, local_ver):
	r_parts = _parse_version(remote_ver)
	l_parts = _parse_version(local_ver)
	size = max(len(r_parts), len(l_parts))
	r_pad = r_parts + (0,) * (size - len(r_parts))
	l_pad = l_parts + (0,) * (size - len(l_parts))
	return r_pad > l_pad


def _fetch_latest_release():
	req = urllib.request.Request(
		GITHUB_API_LATEST,
		headers={
			"User-Agent": f"BitratePro/{__version__} (Enigma2)",
			"Accept": "application/vnd.github+json",
		},
	)
	with urllib.request.urlopen(req, timeout=8) as resp:
		data = json.loads(resp.read().decode("utf-8", "replace"))
	tag = (data.get("tag_name") or "").strip().lstrip("vV")
	notes = (data.get("body") or "").strip()
	ipk_url = ""
	for asset in data.get("assets") or []:
		name = asset.get("name") or ""
		if name.endswith(".ipk"):
			ipk_url = asset.get("browser_download_url") or ""
			break
	return tag, ipk_url, notes


def _run_on_main(callback):
	holder = {"timer": eTimer(), "conn": None}

	def _fire():
		holder["timer"].stop()
		if hasattr(holder["timer"], "callback") and _fire in holder["timer"].callback:
			holder["timer"].callback.remove(_fire)
		holder["conn"] = None
		callback()

	if hasattr(holder["timer"], "callback"):
		holder["timer"].callback.append(_fire)
	else:
		holder["conn"] = holder["timer"].timeout.connect(_fire)
	holder["timer"].start(50, True)


def _install_ipk_on_box(session, dl_url, remote_ver):
	def _finish(err_msg):
		if os.path.exists(UPDATE_IPK_PATH):
			try:
				os.remove(UPDATE_IPK_PATH)
			except OSError:
				pass
		_CHECK_STATE["busy"] = False
		if err_msg:
			session.open(MessageBox, tr("upd_err_install") + err_msg, MessageBox.TYPE_ERROR, timeout=8)
			return

		def _on_restart(answer):
			if answer:
				session.open(TryQuitMainloop, 3)

		session.openWithCallback(
			_on_restart,
			MessageBox,
			tr("upd_done_restart") % remote_ver,
			MessageBox.TYPE_YESNO,
		)

	def _on_opkg_done(result, retval, extra_args=None):
		err_msg = None
		if retval != 0:
			if isinstance(result, bytes):
				result = result.decode("utf-8", "replace")
			err_msg = (str(result or "") or f"opkg exit code {retval}").strip()
		_finish(err_msg)

	def _download_worker():
		err_msg = None
		try:
			req = urllib.request.Request(dl_url, headers={"User-Agent": f"BitratePro/{__version__}"})
			with urllib.request.urlopen(req, timeout=20) as resp:
				payload = resp.read()
			if not payload:
				raise RuntimeError("Downloaded file is empty")
			with open(UPDATE_IPK_PATH, "wb") as out_file:
				out_file.write(payload)
		except (OSError, urllib.error.URLError, RuntimeError, ValueError) as exc:
			err_msg = str(exc)

		def _after_dl():
			if err_msg:
				_finish(err_msg)
				return
			console = Console()
			_CHECK_STATE["console"] = console
			console.ePopen(f"opkg install --force-reinstall {UPDATE_IPK_PATH}", _on_opkg_done)

		_run_on_main(_after_dl)

	_CHECK_STATE["busy"] = True
	threading.Thread(target=_download_worker, daemon=True).start()


def check_for_update(session, auto_check=False):
	if auto_check:
		if not CFG.auto_update_check.value or _CHECK_STATE["done_auto"]:
			return
		try:
			if os.path.exists(AUTO_CHECK_STAMP) and (time.time() - os.path.getmtime(AUTO_CHECK_STAMP)) < AUTO_CHECK_INTERVAL:
				_CHECK_STATE["done_auto"] = True
				return
			with open(AUTO_CHECK_STAMP, "w", encoding="utf-8") as sf:
				sf.write(str(int(time.time())))
		except OSError:
			pass
		_CHECK_STATE["done_auto"] = True
	if _CHECK_STATE["busy"]:
		return
	_CHECK_STATE["busy"] = True

	def _worker():
		result = {"tag": "", "url": "", "notes": "", "err": None}
		try:
			tag, ipk_url, notes = _fetch_latest_release()
			result["tag"] = tag
			result["url"] = ipk_url
			result["notes"] = notes
		except (OSError, urllib.error.URLError, ValueError, KeyError) as exc:
			result["err"] = str(exc)

		def _on_result():
			_CHECK_STATE["busy"] = False
			if result["err"]:
				if not auto_check:
					session.open(MessageBox, tr("upd_err_net") + result["err"], MessageBox.TYPE_ERROR, timeout=6)
				return
			remote_ver = result["tag"]
			if not remote_ver or not result["url"]:
				if not auto_check:
					session.open(MessageBox, tr("upd_err_no_ipk"), MessageBox.TYPE_ERROR, timeout=6)
				return
			if not _is_newer(remote_ver, __version__):
				if not auto_check:
					session.open(MessageBox, tr("upd_latest") % __version__, MessageBox.TYPE_INFO, timeout=5)
				return

			short_notes = result["notes"][:260].strip()
			msg = tr("upd_available") % (remote_ver, __version__)
			if short_notes:
				msg += f"\n\n{short_notes}"

			def _on_confirm(answer):
				if answer:
					session.open(MessageBox, tr("upd_downloading") % remote_ver, MessageBox.TYPE_INFO, timeout=4)
					_install_ipk_on_box(session, result["url"], remote_ver)

			session.openWithCallback(_on_confirm, MessageBox, msg, MessageBox.TYPE_YESNO)

		_run_on_main(_on_result)

	threading.Thread(target=_worker, daemon=True).start()

#!/usr/bin/env python3
import ast
import gettext
import io
import os
import re
import struct
import sys
import tarfile
import time

PACKAGE_NAME = "enigma2-plugin-extensions-bitratepro"
PLUGIN_DEST = "usr/lib/enigma2/python/Plugins/Extensions/BitratePro"
LANGUAGE_DOMAIN = "BitratePro"
ARCH = "all"

PREINST_SCRIPT = """#!/bin/sh
PLUGIN_DIR="/usr/lib/enigma2/python/Plugins/Extensions/BitratePro"
rm -rf "$PLUGIN_DIR/__pycache__" "$PLUGIN_DIR"/*.pyc "$PLUGIN_DIR"/*.pyo 2>/dev/null || true
if [ -f "$PLUGIN_DIR/bitratecalc.so" ]; then
    cp -f "$PLUGIN_DIR/bitratecalc.so" /tmp/.bitratepro_calc.so.bak 2>/dev/null || true
fi
exit 0
"""

POSTINST_SCRIPT = """#!/bin/sh
PLUGIN_DIR="/usr/lib/enigma2/python/Plugins/Extensions/BitratePro"
if [ ! -f "$PLUGIN_DIR/bitratecalc.so" ] && [ -f /tmp/.bitratepro_calc.so.bak ]; then
    if command -v python3 >/dev/null 2>&1; then
        cp -f /tmp/.bitratepro_calc.so.bak "$PLUGIN_DIR/bitratecalc.so"
        python3 -c "import sys; sys.path.insert(0, '$PLUGIN_DIR'); import bitratecalc" >/dev/null 2>&1 || rm -f "$PLUGIN_DIR/bitratecalc.so"
    fi
fi
rm -rf "$PLUGIN_DIR/__pycache__" "$PLUGIN_DIR"/*.pyc "$PLUGIN_DIR"/*.pyo /tmp/.bitratepro_calc.so.bak 2>/dev/null || true
echo "BitratePro installed successfully. Restart Enigma2 GUI to load changes."
exit 0
"""


def get_version(base_dir):
	init_path = os.path.join(base_dir, "src", "bitratepro", "__init__.py")
	if not os.path.exists(init_path):
		return "1.0.0"
	try:
		with open(init_path, encoding="utf-8") as init_file:
			match = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', init_file.read(), re.MULTILINE)
			if match:
				ver = match.group(1).strip()
				return ver[1:] if ver.lower().startswith("v") else ver
	except OSError as exc:
		print(f"Warning: Failed to read version from __init__.py: {exc}")
	return "1.0.0"


def parse_po_messages(po_text):
	messages = {}
	section = None
	msgid_parts = []
	msgstr_parts = []

	def commit_entry():
		if section == "msgstr":
			msgid = "".join(msgid_parts)
			msgstr = "".join(msgstr_parts)
			if msgstr or msgid == "":
				messages[msgid] = msgstr

	for raw_line in po_text.splitlines():
		line = raw_line.strip()
		if not line or line.startswith("#"):
			continue
		if line.startswith("msgid "):
			commit_entry()
			section = "msgid"
			msgid_parts = [ast.literal_eval(line[5:].strip())]
			msgstr_parts = []
		elif line.startswith("msgstr "):
			section = "msgstr"
			msgstr_parts = [ast.literal_eval(line[6:].strip())]
		elif line.startswith('"') and section == "msgid":
			msgid_parts.append(ast.literal_eval(line))
		elif line.startswith('"') and section == "msgstr":
			msgstr_parts.append(ast.literal_eval(line))
	commit_entry()
	return messages


def compile_po_to_mo_bytes(po_path):
	with open(po_path, encoding="utf-8") as po_file:
		messages = parse_po_messages(po_file.read())
	keys = sorted(k.encode("utf-8") for k in messages)
	values = [messages[k.decode("utf-8")].encode("utf-8") for k in keys]
	count = len(keys)
	data_offset = 28 + count * 16

	orig_table = bytearray()
	trans_table = bytearray()
	string_pool = bytearray()

	for item in keys:
		orig_table.extend(struct.pack("<II", len(item), data_offset + len(string_pool)))
		string_pool.extend(item + b"\x00")
	for item in values:
		trans_table.extend(struct.pack("<II", len(item), data_offset + len(string_pool)))
		string_pool.extend(item + b"\x00")

	header = struct.pack("<IIIIIII", 0x950412DE, 0, count, 28, 28 + count * 8, 0, 0)
	mo_data = bytes(header + orig_table + trans_table + string_pool)
	gettext.GNUTranslations(io.BytesIO(mo_data))
	return mo_data


def _add_tar_bytes(tar, arcname, payload, mode=0o644, mtime=None):
	info = tarfile.TarInfo(name=arcname)
	info.size = len(payload)
	info.mtime = int(time.time() if mtime is None else mtime)
	info.uid = 0
	info.gid = 0
	info.uname = "root"
	info.gname = "root"
	info.mode = mode
	tar.addfile(info, io.BytesIO(payload))


def _add_tar_dir(tar, arcname, mtime=None):
	info = tarfile.TarInfo(name=arcname)
	info.type = tarfile.DIRTYPE
	info.size = 0
	info.mtime = int(time.time() if mtime is None else mtime)
	info.uid = 0
	info.gid = 0
	info.uname = "root"
	info.gname = "root"
	info.mode = 0o755
	tar.addfile(info)


def _ensure_tar_dirs(tar, added_dirs, archive_dir, now):
	cur = "."
	if cur not in added_dirs:
		_add_tar_dir(tar, cur, now)
		added_dirs.add(cur)
	for part in archive_dir.strip("/").split("/"):
		if not part or part == ".":
			continue
		cur = f"{cur}/{part}"
		if cur not in added_dirs:
			_add_tar_dir(tar, cur, now)
			added_dirs.add(cur)


def build_control_tar_gz(version):
	control_text = (
		f"Package: {PACKAGE_NAME}\n"
		f"Version: {version}\n"
		"Description: BitratePro - Live video, audio and IPTV bitrate analyzer for Enigma2\n"
		"Section: extra\n"
		"Priority: optional\n"
		"Maintainer: andrejicd\n"
		f"Architecture: {ARCH}\n"
		"Source: https://github.com/andrejicd/BitratePro\n"
		"Replaces: enigma2-plugin-extensions-bitrateviewer\n"
		"Conflicts: enigma2-plugin-extensions-bitrateviewer\n"
	)
	buf = io.BytesIO()
	now = int(time.time())
	with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
		_add_tar_dir(tar, ".", now)
		_add_tar_bytes(tar, "./control", control_text.encode("utf-8"), mode=0o644, mtime=now)
		_add_tar_bytes(tar, "./preinst", PREINST_SCRIPT.encode("utf-8"), mode=0o755, mtime=now)
		_add_tar_bytes(tar, "./postinst", POSTINST_SCRIPT.encode("utf-8"), mode=0o755, mtime=now)
	return buf.getvalue()


def _should_pack_plugin_file(rel_parts, filename):
	if not rel_parts or rel_parts[0] in ("bitratecalc", "__pycache__", "locale"):
		return False
	if filename in ("Makefile", "Makefile.am", "Makefile.in"):
		return False
	return filename.endswith((".py", ".info", ".png", ".xml", ".so"))


def _pack_locales_into_tar(tar, added_dirs, plugin_src_dir, now):
	locale_dir = os.path.join(plugin_src_dir, "locale")
	if not os.path.isdir(locale_dir):
		return
	for entry in sorted(os.listdir(locale_dir)):
		if not entry.endswith(".po"):
			continue
		lang = os.path.splitext(entry)[0]
		mo_bytes = compile_po_to_mo_bytes(os.path.join(locale_dir, entry))
		mo_arc = f"./{PLUGIN_DEST}/locale/{lang}/LC_MESSAGES/{LANGUAGE_DOMAIN}.mo"
		_ensure_tar_dirs(tar, added_dirs, os.path.dirname(mo_arc), now)
		_add_tar_bytes(tar, mo_arc, mo_bytes, mode=0o644, mtime=now)


def build_data_tar_gz(plugin_src_dir):
	buf = io.BytesIO()
	now = int(time.time())
	added_dirs = set()
	with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
		_ensure_tar_dirs(tar, added_dirs, PLUGIN_DEST, now)
		for root, _, files in os.walk(plugin_src_dir):
			for fname in sorted(files):
				full_path = os.path.join(root, fname)
				rel_path = os.path.relpath(full_path, plugin_src_dir).replace("\\", "/")
				if not _should_pack_plugin_file(rel_path.split("/"), fname):
					continue
				arc_path = f"./{PLUGIN_DEST}/{rel_path}"
				_ensure_tar_dirs(tar, added_dirs, os.path.dirname(arc_path), now)
				with open(full_path, "rb") as src_file:
					payload = src_file.read()
				mode = 0o755 if fname.endswith(".so") else 0o644
				_add_tar_bytes(tar, arc_path, payload, mode=mode, mtime=os.path.getmtime(full_path))
		_pack_locales_into_tar(tar, added_dirs, plugin_src_dir, now)
	return buf.getvalue()


def format_ar_header(name, size, timestamp=0, owner=0, group=0, mode=0o100644):
	name_bytes = name.encode("ascii")
	if len(name_bytes) > 16:
		raise ValueError(f"Filename too long for ar archive: {name}")
	header = (
		name_bytes.ljust(16)
		+ str(int(timestamp)).encode("ascii").ljust(12)
		+ str(int(owner)).encode("ascii").ljust(6)
		+ str(int(group)).encode("ascii").ljust(6)
		+ f"{mode:o}".encode("ascii").ljust(8)
		+ str(int(size)).encode("ascii").ljust(10)
		+ b"\x60\x0a"
	)
	if len(header) != 60:
		raise ValueError(f"Invalid AR header size: {len(header)}")
	return header


def write_ipk_archive(output_path, members):
	now = int(time.time())
	with open(output_path, "wb") as ar_file:
		ar_file.write(b"!<arch>\n")
		for name, payload in members:
			ar_file.write(format_ar_header(name, len(payload), timestamp=now))
			ar_file.write(payload)
			if len(payload) % 2 != 0:
				ar_file.write(b"\n")


def verify_ipk(ipk_path):
	print("\nVerifikacija strukture .ipk paketa:")
	with open(ipk_path, "rb") as ipk_file:
		if ipk_file.read(8) != b"!<arch>\n":
			raise RuntimeError("Nevažeći Unix AR potpis!")
		print("  [OK] Validan Unix AR potpis: !<arch>")
		while True:
			header = ipk_file.read(60)
			if not header:
				break
			name = header[:16].decode("ascii", "ignore").strip()
			size = int(header[48:58].decode("ascii", "ignore").strip())
			data = ipk_file.read(size)
			if size % 2 != 0:
				ipk_file.read(1)
			print(f"  [OK] Član arhive: {name:<16} ({size} bajtova)")
			if name in ("control.tar.gz", "data.tar.gz"):
				with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
					for info in tar.getmembers():
						if info.isfile():
							print(f"       - {info.name} (mode={oct(info.mode)}, {info.size} B)")


def main():
	base_dir = os.path.dirname(os.path.abspath(__file__))
	plugin_src_dir = os.path.join(base_dir, "src", "bitratepro")
	if not os.path.isdir(plugin_src_dir):
		raise FileNotFoundError(f"Plugin source directory not found: {plugin_src_dir}")

	version = sys.argv[1] if len(sys.argv) > 1 else get_version(base_dir)
	ipk_filename = f"{PACKAGE_NAME}_{version}_{ARCH}.ipk"
	ipk_path = os.path.join(base_dir, ipk_filename)

	print("=" * 60)
	print(f"Pakovanje Enigma2 IPK paketa: {PACKAGE_NAME}")
	print(f"Verzija:      {version}")
	print(f"Arhitektura:  {ARCH}")
	print("=" * 60)

	control_gz = build_control_tar_gz(version)
	data_gz = build_data_tar_gz(plugin_src_dir)
	write_ipk_archive(
		ipk_path,
		[
			("debian-binary", b"2.0\n"),
			("control.tar.gz", control_gz),
			("data.tar.gz", data_gz),
		],
	)
	verify_ipk(ipk_path)

	size_kb = os.path.getsize(ipk_path) / 1024.0
	print("=" * 60)
	print(f"USPEŠNO KREIRAN PAKET: {ipk_filename} ({size_kb:.2f} KB)")
	print(f"Putanja: {ipk_path}")
	print("=" * 60)


if __name__ == "__main__":
	main()

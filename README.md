# BitratePro for Enigma2 (E²)

**BitratePro** is a modern, real-time **Video, Audio, and IPTV Stream Bitrate Analyzer** for **Enigma2** receivers (ARM, AArch64, and MIPS). Built with a pure-Python Linux DVB `DMX_OUT_TSDEMUX_TAP` engine (no architecture-specific `.so` binary required) and `/proc/net/dev` fallback for IPTV streams.

---

## Screenshots

| Full Analyzer (Dashboard) | Medium (Table) |
| :---: | :---: |
| ![Full Analyzer](Screenshot/screenshot1.jpg) | ![Medium Table](Screenshot/screenshot2.jpg) |

| Compact (Mini OSD) | Settings |
| :---: | :---: |
| ![Compact Mini OSD](Screenshot/screenshot3.jpg) | ![Settings](Screenshot/screenshot4.jpg) |

---

## Features

- **3 Display Modes (`YELLOW` button to cycle):**
  1. **Compact (Mini OSD):** Clean, large-font overlay (`Video`, `Audio`, `Total` + slim bar). Zero clutter when auto-shown with InfoBar.
  2. **Medium (Table):** Compact `500 px` table with channel name, resolution/codec, `Cur / Min / Max / Avg`, and total bitrate + duration.
  3. **Full Analyzer (Dashboard):** Channel Picon, orbital position & provider, resolution/FPS & Video/Audio codecs, VPID/APID (dec & hex), CA/encryption info, live **SNR% & AGC%** bars, Video/Audio/Total cards, session peak/MB/duration, and a **20-bar live graphical histogram**.
- **Automatic Display with InfoBar / On Channel Change:**
  - Shows automatically whenever **InfoBar** is on screen (default: `With InfoBar`), or on a timed duration (`5 s`, `10 s`, `15 s`, `30 s`, `Always`), or turned `Off`.
  - Automatically hides when InfoBar closes or another menu/channel list opens.
- **Moveable On-Screen Position with Remote (`BLUE → Position` or `MENU`):**
  - Independent saved `X / Y` coordinates for **Compact Mini OSD** and **Medium (Table)** overlays.
  - Arrows move by `15 px`, keys `2 / 8 / 4 / 6` move by `60 px`, `OK` / `GREEN` saves, `YELLOW` resets to default corner.
- **Main Menu (`MENU`) & Persistent Settings (`BLUE`):**
  - UI Language: **Srpski** / **English** (instant switch)
  - Startup View Mode: `Full`, `Medium`, `Compact`
  - Auto-show Mode & Duration (`With InfoBar`, `5–30 s`, `Always`, `Off`)
  - Refresh Interval (`0.5 s` – `3.0 s`), Units (`Auto`, `kbit/s`, `Mbit/s`)
  - Measurement Engine (`ES Payload 184/188`, `TS Raw 188B`, `IPTV Net-RX`)
  - Background Transparency (`Semi`, `Solid`, `Glass`), Video Bar Max Scale (`15–80 Mbit/s`)
  - Export report to `/tmp/bitratepro_report.txt` & open Signal Finder / Satfinder
- **Universal Compatibility:** Standalone plugin (`Architecture: all` `.ipk`) for **Octagon SF8008**, **Vu+**, **Dreambox**, **Zgemma**, OpenATV, OpenPLi, and other Enigma2 images — installs completely independently without replacing or conflicting with any other plugin.

---

## Remote Controls

| Key | Action |
| :--- | :--- |
| `RED` / `EXIT` | Close BitratePro and release demux/timer resources |
| `GREEN` | Reset `Min / Max / Avg`, Peak, Data MB, and histogram |
| `YELLOW` | Cycle view: **Full → Medium → Compact → Full** |
| `BLUE` | Open **Settings** (with `BLUE → Position` to move overlays) |
| `MENU` | Open **Main Menu** (Settings, Positioner, Export report, Signal Finder, About) |
| `INFO` / `EPG` | Show detailed channel, PID, and session info popup |
| `UP` / `DOWN` / `LEFT` / `RIGHT` | Zap channels live while keeping BitratePro open |

---

## Quick Installation (Telnet / SSH)

```sh
wget -qO- https://raw.githubusercontent.com/andrejicd/BitratePro/main/installer.sh | sh
```

Or download the latest `.ipk` from [Releases](https://github.com/andrejicd/BitratePro/releases), upload it to `/tmp/`, and run:

```sh
opkg install --force-reinstall /tmp/enigma2-plugin-extensions-bitratepro_1.0.0_all.ipk
init 4 && sleep 2 && init 3
```

---

## Build `.ipk` Locally

```bash
python build_ipk.py
```

Generates `enigma2-plugin-extensions-bitratepro_1.0.0_all.ipk`.

---

## License

Released under the **GNU General Public License v3.0 (GPLv3)**. See [LICENSE.txt](LICENSE.txt) for details.

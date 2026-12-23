#!/bin/sh
# BitratePro Enigma2 Installer
# https://github.com/andrejicd/BitratePro

REPO="andrejicd/BitratePro"
TMP_IPK="/tmp/bitratepro.ipk"

echo "=========================================="
echo "  BitratePro - Enigma2 Installer"
echo "=========================================="

API_URL="https://api.github.com/repos/$REPO/releases/latest"
DL_URL=$(wget -qO- "$API_URL" | grep -oE '"browser_download_url":\s*"[^"]+\.ipk"' | head -n 1 | cut -d'"' -f4)

if [ -z "$DL_URL" ]; then
    echo "Error: Could not find latest .ipk release URL."
    exit 1
fi

echo "Downloading: $DL_URL"
wget -qO "$TMP_IPK" "$DL_URL"
if [ ! -s "$TMP_IPK" ]; then
    echo "Error: Download failed."
    exit 1
fi

echo "Installing BitratePro..."
opkg install --force-reinstall "$TMP_IPK"
rm -f "$TMP_IPK"

echo "Restarting Enigma2 GUI..."
init 4 && sleep 2 && init 3
exit 0

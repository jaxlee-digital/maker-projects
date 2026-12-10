#!/usr/bin/env bash
# Update Wi-Fi in the PyPortal's settings.toml. Prompts locally; nothing is logged.
set -euo pipefail
D=$(lsblk -rno NAME,LABEL | awk '$2=="CIRCUITPY"{print "/dev/"$1; exit}')
[ -z "$D" ] && { echo "PyPortal (CIRCUITPY) not found. Is it plugged in?"; exit 1; }
M=$(lsblk -no MOUNTPOINT "$D" | head -1)
if [ -z "$M" ]; then udisksctl mount -b "$D" >/dev/null; M=$(lsblk -no MOUNTPOINT "$D" | head -1); fi
F="$M/settings.toml"
[ -f "$F" ] || { echo "No settings.toml on $M"; exit 1; }
read -r -p "Wi-Fi name (SSID, case-sensitive): " SSID
read -r -s -p "Wi-Fi password: " PW; echo
WIFI_SSID="$SSID" WIFI_PW="$PW" python3 - "$F" <<'EOF'
import json, os, sys
f = sys.argv[1]
vals = {"CIRCUITPY_WIFI_SSID": os.environ["WIFI_SSID"], "CIRCUITPY_WIFI_PASSWORD": os.environ["WIFI_PW"]}
out = []
for line in open(f):
    key = line.split("=")[0].strip()
    out.append("%s = %s\n" % (key, json.dumps(vals.pop(key))) if key in vals else line)
for key, val in vals.items():
    out.append("%s = %s\n" % (key, json.dumps(val)))
open(f, "w").write("".join(out))
EOF
sync
echo "Saved. The PyPortal will restart on its own in a few seconds."

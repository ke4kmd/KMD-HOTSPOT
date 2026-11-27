#!/usr/bin/env bash
# Connect Pi Wi-Fi to a phone's PERSONAL HOTSPOT or ordinary Wi-Fi router.
set -euo pipefail
if (( EUID != 0 )); then echo "Use sudo" >&2; exit 1; fi
if ! command -v nmcli >/dev/null; then echo "NetworkManager/nmcli not installed" >&2; exit 1; fi
IFACE="${KMD_WIFI_IFACE:-wlan0}"
if ! nmcli -t -f DEVICE,TYPE device status | grep -Fxq "$IFACE:wifi"; then echo "No Wi-Fi interface $IFACE; use a supported USB adapter if needed" >&2; exit 1; fi
if [[ "${1:-}" == '--scan' ]]; then nmcli -f IN-USE,SSID,SIGNAL,SECURITY device wifi list ifname "$IFACE" --rescan yes; exit 0; fi
if [[ $# -ne 1 ]]; then echo "Usage: sudo bash scripts/wifi-connect.sh --scan | 'Phone hotspot SSID'" >&2; exit 2; fi
SSID="$1"
if [[ -z "$SSID" || ${#SSID} -gt 32 ]]; then echo 'Invalid SSID' >&2; exit 2; fi
# Never accept a password on the command line (visible to other processes).
read -r -s -p 'Hotspot Wi-Fi password: ' PASS; echo
if [[ ${#PASS} -lt 8 || ${#PASS} -gt 63 ]]; then echo 'WPA passphrase must be 8-63 characters' >&2; exit 2; fi
CON="kmd-uplink-${SSID//[^a-zA-Z0-9_-]/_}"
# nmcli creates a persistent connection; credential is passed via a temporary root-only file.
TMP="$(mktemp)"; chmod 600 "$TMP"; trap 'rm -f "$TMP"' EXIT
printf '802-11-wireless-security.psk:%s\n' "$PASS" > "$TMP"
unset PASS
nmcli connection delete "$CON" >/dev/null 2>&1 || true
nmcli connection add type wifi ifname "$IFACE" con-name "$CON" ssid "$SSID" >/dev/null
nmcli connection modify "$CON" wifi-sec.key-mgmt wpa-psk connection.autoconnect yes connection.autoconnect-priority 30 ipv4.method auto ipv6.method auto
nmcli --wait 45 connection up "$CON" passwd-file "$TMP"
echo 'Connected. Check IP with: hostname -I; dashboard: http://kmdhotspot.local/'

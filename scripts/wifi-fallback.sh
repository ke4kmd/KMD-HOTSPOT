#!/usr/bin/env bash
set -euo pipefail
# Only create fallback on a disconnected managed Wi-Fi interface.
exec 9>/run/kmd-wifi-fallback.lock
flock -n 9 || exit 0
nmcli radio wifi on
iface=$(nmcli -t -f DEVICE,TYPE,STATE device status | awk -F: '$2=="wifi" && $3=="disconnected" {print $1; exit}')
[[ -n "$iface" ]] || exit 0
# Allow saved connections to finish activation before fallback.
sleep 20
[[ "$(nmcli -g GENERAL.STATE device show "$iface")" == 30* ]] || exit 0
[[ "$(nmcli -g WIFI-PROPERTIES.AP device show "$iface")" == yes ]] || exit 0
# Device-specific setup credential must be provisioned by the owner on boot media.
keyfile=/boot/firmware/kmd-setup-password.txt
[[ -f "$keyfile" ]] || { echo "Missing owner-provisioned setup password; AP not started"; exit 0; }
IFS= read -r psk < "$keyfile" || true
[[ "$psk" =~ ^[A-Za-z0-9_-]{12,63}$ ]] || { echo "Invalid setup password"; exit 1; }
umask 077
name=kmd-setup
if ! nmcli connection show "$name" >/dev/null 2>&1; then
  nmcli connection add type wifi ifname "$iface" con-name "$name" ssid KMD-HOTSPOT connection.autoconnect no 802-11-wireless.mode ap 802-11-wireless.band bg ipv4.method shared ipv4.addresses 192.168.50.1/24 ipv6.method disabled wifi-sec.key-mgmt wpa-psk
fi
# Persist credential in root-only NetworkManager profile; avoid command-line secret.
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
printf '802-11-wireless-security.psk:%s\n' "$psk" > "$tmp"
unset psk
nmcli --wait 45 connection up "$name" ifname "$iface" passwd-file "$tmp"

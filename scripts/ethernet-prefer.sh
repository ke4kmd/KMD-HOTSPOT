#!/usr/bin/env bash
# Explicit opt-in: set wired preference on an existing DHCP Ethernet connection.
set -euo pipefail
[[ $EUID == 0 && $# == 1 ]] || { echo 'Usage: sudo bash scripts/ethernet-prefer.sh INTERFACE'; exit 1; }
iface=$1
[[ $iface =~ ^[a-zA-Z0-9_.-]+$ ]] || exit 1
[[ $(nmcli -g GENERAL.TYPE device show "$iface") == ethernet ]] || { echo 'Not an Ethernet device'; exit 1; }
uuid=$(nmcli -g GENERAL.CON-UUID device show "$iface")
[[ $uuid =~ ^[a-fA-F0-9-]{36}$ ]] || { echo 'Connect cable and activate a DHCP profile first'; exit 1; }
[[ $(nmcli -g ipv4.method connection show uuid "$uuid") == auto ]] || { echo 'Existing connection is not DHCP; no change made'; exit 1; }
nmcli connection modify uuid "$uuid" connection.autoconnect yes ipv4.route-metric 50 ipv6.route-metric 50
printf 'Saved wired route metric 50. Reconnect Ethernet locally or reboot to apply. Wi-Fi remains configured; check its route metric is higher. No live connection was restarted.\n'

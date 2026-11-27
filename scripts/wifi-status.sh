#!/usr/bin/env bash
set -euo pipefail
command -v nmcli >/dev/null || { echo 'NetworkManager unavailable'; exit 1; }
nmcli -f DEVICE,TYPE,STATE,CONNECTION device status
printf '\nWi-Fi links:\n'
nmcli -f IN-USE,SSID,SIGNAL,SECURITY device wifi list --rescan no || true
printf '\nIP addresses:\n'
hostname -I

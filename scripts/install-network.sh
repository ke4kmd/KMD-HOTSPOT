#!/usr/bin/env bash
set -euo pipefail
(( EUID == 0 )) || { echo 'Use sudo' >&2; exit 1; }
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y network-manager avahi-daemon iproute2
systemctl enable --now NetworkManager avahi-daemon
printf 'NetworkManager ready. Connect to phone hotspot using scripts/wifi-connect.sh.\n'

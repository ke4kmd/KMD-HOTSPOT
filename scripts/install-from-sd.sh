#!/usr/bin/env bash
# Intended to be run ON a booted Raspberry Pi OS system after imaging the SD card.
set -euo pipefail
(( EUID == 0 )) || { echo 'Run with sudo' >&2; exit 1; }
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ "$(uname -m)" != arm* && "$(uname -m)" != aarch64 ]]; then echo 'WARNING: not running on ARM hardware' >&2; fi
bash scripts/install-network.sh
bash scripts/install.sh
cat <<'MSG'
KMD dashboard installed on the SD-card OS. Native MMDVM gateways still need building:
  sudo bash scripts/build-radio-stack.sh
For cellular internet, enable Personal Hotspot on your phone and run:
  sudo bash scripts/wifi-connect.sh --scan
  sudo bash scripts/wifi-connect.sh 'Your phone hotspot name'
The Pi will reconnect automatically when the phone hotspot is in range.
MSG

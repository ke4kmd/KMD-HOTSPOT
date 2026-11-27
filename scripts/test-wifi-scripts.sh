#!/usr/bin/env bash
set -euo pipefail
for f in scripts/wifi-connect.sh scripts/wifi-status.sh scripts/install-network.sh scripts/install-from-sd.sh; do bash -n "$f"; done
echo 'Wi-Fi provisioning scripts: syntax OK'

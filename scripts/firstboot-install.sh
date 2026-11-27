#!/usr/bin/env bash
set -euo pipefail
# Runs on the first Raspberry Pi OS boot. Requires internet for apt/pip.
cd /opt/kmd-firstboot
if bash scripts/install-from-sd.sh; then
  mkdir -p /var/lib/kmd-hotspot
  touch /var/lib/kmd-hotspot/firstboot-complete
  systemctl disable kmd-firstboot.service || true
else
  echo 'KMD first boot installation failed; inspect journalctl -u kmd-firstboot' >&2
  exit 1
fi

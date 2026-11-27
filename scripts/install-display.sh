#!/usr/bin/env bash
set -euo pipefail
(( EUID == 0 )) || { echo 'Run with sudo' >&2; exit 1; }
[[ -x /opt/kmd-hotspot/.venv/bin/pip ]] || { echo 'Install KMD dashboard first' >&2; exit 1; }
/opt/kmd-hotspot/.venv/bin/pip install 'Pillow>=9,<12' 'luma.oled>=3,<4' 'luma.lcd>=2,<3'
for g in i2c spi; do getent group "$g" >/dev/null && usermod -aG "$g" kmd; done
systemctl daemon-reload
systemctl enable --now kmd-display.service
echo 'Enable I2C or SPI in raspi-config and reboot. Verify wiring and board driver before activating.'

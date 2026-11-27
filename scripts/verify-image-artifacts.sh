#!/usr/bin/env bash
# Run inside the target OS image after build, or on the target Pi after flashing.
set -euo pipefail
for f in /opt/kmd-hotspot/app.py /opt/kmd-hotspot/.venv/bin/waitress-serve /etc/systemd/system/kmd-dashboard.service; do
  [[ -f "$f" ]] || { echo "FAIL missing $f" >&2; exit 1; }
done
for b in MMDVM-Host DMRGateway YSFGateway P25Gateway NXDNGateway; do
  [[ -x "/usr/local/bin/$b" ]] || { echo "FAIL missing /usr/local/bin/$b" >&2; exit 1; }
done
/opt/kmd-hotspot/.venv/bin/python -c 'import flask, waitress, kmd.web'
echo 'PASS: application and core RF executables present. NOT a hardware or boot certification.'

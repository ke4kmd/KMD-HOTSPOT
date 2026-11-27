#!/usr/bin/env bash
# Optional amateur/educational upstream bridges; never start automatically.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
id kmd >/dev/null
apt-get update
apt-get install -y git build-essential
src=/usr/local/src/kmd-upstream/MMDVM_CM
mkdir -p "$(dirname "$src")"
[[ -d "$src/.git" ]] || git clone --depth 1 https://github.com/juribeparada/MMDVM_CM.git "$src"
git -C "$src" rev-parse HEAD
install -d -m 0750 -o root -g kmd /etc/kmd-hotspot/bridges
for mode in DMR2P25 P252DMR YSF2P25 USRP2P25 DMR2NXDN NXDN2DMR YSF2NXDN; do
  (cd "$src/$mode"; make -j1)
  install -m 0755 "$src/$mode/$mode" "/usr/local/bin/$mode"
  install -m 0640 -o root -g kmd "$src/$mode/$mode.ini" "/etc/kmd-hotspot/bridges/$mode.example.ini"
done
systemctl daemon-reload
echo 'Configure an example as a live .ini, then start only the selected bridge. No service started.'

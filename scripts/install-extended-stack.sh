#!/usr/bin/env bash
# Fetch/build on the target Pi. No firmware is flashed and no bridge is started.
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo'; exit 1; }
apt-get update
apt-get install -y git build-essential libssl-dev
src=/usr/local/src/kmd-upstream
mkdir -p "$src"
fetch() { local name=$1 url=$2; if [[ ! -d "$src/$name/.git" ]]; then git clone --depth 1 "$url" "$src/$name"; fi; git -C "$src/$name" rev-parse HEAD; }
fetch DStarGateway https://github.com/g4klx/DStarGateway.git
(cd "$src/DStarGateway"; make -j1)
install -m 0755 "$src/DStarGateway/DStarGateway" /usr/local/bin/DStarGateway
install -d /usr/local/share/dstargateway.d /etc/kmd-hotspot/dstar-hosts
# Copy upstream announcement and host files, if present, without overwriting local files.
while IFS= read -r -d '' f; do cp -n "$f" /usr/local/share/dstargateway.d/; done < <(find "$src/DStarGateway" -type f \( -name '*.ambe' -o -name '*.indx' -o -name '*Hosts.txt' \) -print0)
fetch MMDVM_HS https://github.com/juribeparada/MMDVM_HS.git
fetch MMDVM https://github.com/g4klx/MMDVM.git
fetch MMDVM-CrossMode https://github.com/g4klx/MMDVM-CrossMode.git
(cd "$src/MMDVM-CrossMode"; make -j1)
install -m 0755 "$src/MMDVM-CrossMode/MMDVM-CrossMode" /usr/local/bin/MMDVM-CrossMode
install -m 0640 -o root -g kmd "$src/MMDVM-CrossMode/MMDVM-CrossMode.ini" /etc/kmd-hotspot/CrossMode.example.ini
fetch MMDVM-Transcoder https://github.com/g4klx/MMDVM-Transcoder.git
printf '%s\n' 'Sources staged. Select exact board firmware and configure bridge manually; see README. No RF activated.'

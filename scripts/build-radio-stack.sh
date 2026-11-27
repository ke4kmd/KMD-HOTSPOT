#!/usr/bin/env bash
# Optional source build. Requires internet on the Raspberry Pi; builds upstream programs.
set -euo pipefail
if (( EUID != 0 )); then echo 'Run with sudo' >&2; exit 1; fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y git build-essential libssl-dev nlohmann-json3-dev libmosquitto-dev
SRC=/usr/local/src/kmd-upstream
mkdir -p "$SRC"
# Pin these repositories to reviewed commits before deployment on production systems.
for pair in 'MMDVM-Host:MMDVM-Host' 'DMRGateway:DMRGateway' 'YSFClients:YSFClients' 'P25Clients:P25Clients' 'NXDNClients:NXDNClients'; do
  repo=${pair%%:*}; dir=${pair##*:}
  if [[ ! -d "$SRC/$dir/.git" ]]; then git clone --depth=1 "https://github.com/g4klx/$repo.git" "$SRC/$dir"; fi
  echo "Building $dir (single job for older Pi boards)..."
  (cd "$SRC/$dir" && make -j1)
done
# Verify exact binary names; never silently install a wrong executable.
install_binary() {
  local repo="$1" name="$2"; shift 2
  local candidate
  for candidate in "$@"; do
    if [[ -f "$SRC/$repo/$candidate" && -x "$SRC/$repo/$candidate" ]]; then
      install -m 0755 "$SRC/$repo/$candidate" "/usr/local/bin/$name"
      echo "Installed $name"
      return
    fi
  done
  echo "Could not locate $name under $repo; inspect the upstream build output" >&2
  exit 1
}
install_binary MMDVM-Host MMDVM-Host MMDVM-Host
install_binary DMRGateway DMRGateway DMRGateway
install_binary YSFClients YSFGateway YSFGateway/YSFGateway YSFGateway
install_binary P25Clients P25Gateway P25Gateway/P25Gateway P25Gateway
install_binary NXDNClients NXDNGateway NXDNGateway/NXDNGateway NXDNGateway
printf '\nCore RF binaries installed. DAPNET and additional bridges remain optional and require separate setup. Populate /etc/kmd-hotspot/{YSFHosts.json,FCSRooms.txt,P25Hosts.json,NXDNHosts.json} from trusted gateway host directories as needed.\n'
printf 'Build completed; use the KMD dashboard to configure and Apply.\n'

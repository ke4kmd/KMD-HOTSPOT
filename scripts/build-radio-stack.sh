#!/usr/bin/env bash
# Optional source build. Requires internet on the Raspberry Pi; builds upstream programs.
set -euo pipefail
if (( EUID != 0 )); then echo 'Run with sudo' >&2; exit 1; fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y git build-essential libssl-dev nlohmann-json3-dev libmosquitto-dev
SRC=/usr/local/src/kmd-upstream
mkdir -p "$SRC"
# Fixed candidate revisions; license and security approval remain separate.
declare -A pins=(
  [MMDVM-Host]=456ecdfb31505d0f3db4e8738cd3f8287f8809a0
  [DMRGateway]=d75d466c4bb4168a67ea6b36b006a05865b87f97
  [YSFClients]=b709e418f21000ebbad0b9599ff0158a7b216137
  [P25Clients]=9893f49d3597863e6143216bb573e9f773e051f7
  [NXDNClients]=4286c0a89d2665b4256eab3507ae38d30fa642fc
)
for pair in 'MMDVM-Host:MMDVM-Host' 'DMRGateway:DMRGateway' 'YSFClients:YSFClients' 'P25Clients:P25Clients' 'NXDNClients:NXDNClients'; do
  repo=${pair%%:*}; dir=${pair##*:}
  if [[ ! -d "$SRC/$dir/.git" ]]; then git init "$SRC/$dir"; fi
  git -C "$SRC/$dir" fetch --depth=1 "https://github.com/g4klx/$repo.git" "${pins[$repo]}"
  git -C "$SRC/$dir" checkout --detach FETCH_HEAD
  test "$(git -C "$SRC/$dir" rev-parse HEAD)" = "${pins[$repo]}"
  # Preserve the exact tracked source before compilation, including build scripts.
  mkdir -p /usr/share/kmd-release-inventory/radio-source
  git -C "$SRC/$dir" archive --format=tar.gz --prefix="$dir/" HEAD > "/usr/share/kmd-release-inventory/radio-source/$dir-${pins[$repo]}.tar.gz"
  gzip -t "/usr/share/kmd-release-inventory/radio-source/$dir-${pins[$repo]}.tar.gz"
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

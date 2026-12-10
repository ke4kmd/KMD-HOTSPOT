#!/usr/bin/env bash
# Build-time installation into a Raspberry Pi OS disk image.
# No application downloads or KMD installer are needed on first boot.
# Requires a compatible Raspberry Pi OS image, Linux root, and build-time internet.
set -euo pipefail
if (( $# != 2 )); then echo 'Usage: sudo bash scripts/build-preinstalled-sd-image.sh BASE_PI_OS.img KMD-READY.img' >&2; exit 2; fi
(( EUID == 0 )) || { echo 'Run on Linux as root' >&2; exit 1; }
for c in losetup mount umount chroot findmnt blkid realpath df stat cp awk sync; do command -v "$c" >/dev/null || { echo "Missing: $c" >&2; exit 1; }; done
SRC="$(realpath "$1")"; DST="$(realpath -m "$2")"
[[ -f "$SRC" && "$SRC" != "$DST" ]] || { echo 'Missing source image or identical paths' >&2; exit 1; }
BASE="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; LOOP=''; MOUNTS=(); SUCCESS=0
cleanup(){ set +e; for ((i=${#MOUNTS[@]}-1;i>=0;i--)); do umount -R "${MOUNTS[i]}"; done; [[ -z "$LOOP" ]] || losetup -d "$LOOP"; rm -rf "$TMP"; if (( SUCCESS != 1 )); then rm -f -- "$DST"; fi; }
trap cleanup EXIT
cp --reflink=auto -- "$SRC" "$DST"
# A failed build must not leave an output named as a ready-to-flash image.
SUCCESS=0
LOOP="$(losetup --find --show --partscan "$DST")"
[[ -b "${LOOP}p2" ]] || { echo 'No root partition (p2) found' >&2; exit 1; }
mkdir -p "$TMP/root"; mount "${LOOP}p2" "$TMP/root"; MOUNTS+=("$TMP/root")
[[ -f "$TMP/root/etc/os-release" && -x "$TMP/root/bin/bash" ]] || { echo 'Not a supported Linux root filesystem' >&2; exit 1; }
# Check for sufficient room before installing packages; do not silently overfill the image.
FREE_KB="$(df -Pk "$TMP/root" | awk 'END{print $4}')"
if (( FREE_KB < 1800000 )); then
  echo "Base image has only ${FREE_KB} KiB free; provide an expanded base image with at least 1.8 GiB free." >&2
  exit 1
fi
# Avoid overwriting a running Pi-Star installation or modifying a preconfigured image.
[[ ! -e "$TMP/root/opt/kmd-hotspot" ]] || { echo 'KMD already installed in base image; use a clean Raspberry Pi OS image' >&2; exit 1; }
if [[ -b "${LOOP}p1" ]]; then mkdir -p "$TMP/root/boot/firmware"; mount "${LOOP}p1" "$TMP/root/boot/firmware"; MOUNTS+=("$TMP/root/boot/firmware"); fi
mkdir -p "$TMP/root/opt/kmd-build"; cp -a "$BASE/kmd" "$BASE/templates" "$BASE/static" "$BASE/scripts" "$BASE/systemd" "$BASE/app.py" "$BASE/requirements.txt" "$BASE/README.md" "$TMP/root/opt/kmd-build/"
# Native ARM Linux builds can use chroot directly; cross-architecture builds need binfmt/qemu configured.
for d in dev proc sys; do mkdir -p "$TMP/root/$d"; mount --bind "/$d" "$TMP/root/$d"; MOUNTS+=("$TMP/root/$d"); done
mkdir -p "$TMP/root/dev/pts"; mount --bind /dev/pts "$TMP/root/dev/pts"; MOUNTS+=("$TMP/root/dev/pts")
mkdir -p "$TMP/root/run"; mount -t tmpfs tmpfs "$TMP/root/run"; MOUNTS+=("$TMP/root/run")
# DNS for apt/pip at build time, never on first boot.
# Preserve target DNS configuration and restore it after build.
if [[ -e "$TMP/root/etc/resolv.conf" || -L "$TMP/root/etc/resolv.conf" ]]; then
  cp -a "$TMP/root/etc/resolv.conf" "$TMP/original-resolv.conf"
fi
rm -f "$TMP/root/etc/resolv.conf"
cp -L /etc/resolv.conf "$TMP/root/etc/resolv.conf"
# Do not allow packages to start daemons during image construction.
printf '#!/bin/sh\nexit 101\n' > "$TMP/root/usr/sbin/policy-rc.d"; chmod 755 "$TMP/root/usr/sbin/policy-rc.d"
if ! chroot "$TMP/root" /usr/bin/env KMD_IMAGE_BUILD=1 /bin/bash -c 'cd /opt/kmd-build && bash scripts/install.sh'; then
  echo 'Image provisioning failed. Verify compatible ARM chroot/binfmt, internet, and available root filesystem space.' >&2
  exit 1
fi
# Refresh installed binaries from the source families superseded since the base image.
chroot "$TMP/root" /usr/bin/env DEBIAN_FRONTEND=noninteractive /bin/bash -euo pipefail <<'PACKAGES'
if dpkg-query -W -f='${db:Status-Status}' rpi-connect-lite 2>/dev/null | grep -qx installed; then
  # Optional remote-access client has no matching published source. Refuse collateral removals.
  removals=$(LC_ALL=C apt-get -s purge rpi-connect-lite | awk '/^(Remv|Purg) / {print $2}')
  [[ "$removals" == rpi-connect-lite ]]
  apt-get purge -y rpi-connect-lite
fi
installed=$(dpkg-query -W -f='${db:Status-Status}\t${source:Package}\t${binary:Package}\n')
mapfile -t refresh < <(awk '$1=="installed" && ($2=="firmware-nonfree" || $2=="glibc" || $2=="wpa") {print $3}' <<< "$installed")
if (( ${#refresh[@]} )); then
  apt-get install -y --only-upgrade --no-remove "${refresh[@]}"
fi
PACKAGES
# Install and verify core RF programs DURING IMAGE BUILD, not on the first boot.
# The build intentionally fails if any required upstream program is unavailable.
if ! chroot "$TMP/root" /usr/bin/env DEBIAN_FRONTEND=noninteractive /bin/bash -c 'cd /opt/kmd-build && bash scripts/build-radio-stack.sh'; then
  echo 'Core RF stack build failed. Image is NOT ready to flash; inspect upstream build logs.' >&2
  exit 1
fi
for binary in MMDVM-Host DMRGateway YSFGateway P25Gateway NXDNGateway; do
  [[ -x "$TMP/root/usr/local/bin/$binary" ]] || { echo "Missing RF executable: $binary" >&2; exit 1; }
done
rm -f "$TMP/root/usr/sbin/policy-rc.d"
# The application and its dependencies are already installed; disable legacy first-boot installer.
rm -f "$TMP/root/etc/systemd/system/multi-user.target.wants/kmd-firstboot.service"
chroot "$TMP/root" /bin/bash -c 'cd /opt/kmd-hotspot && .venv/bin/python -c "import flask, waitress, kmd.web"'  
# Verify systemd services and application artifacts exist before declaring success.
for f in "$TMP/root/etc/systemd/system/kmd-dashboard.service" "$TMP/root/opt/kmd-hotspot/app.py" "$TMP/root/opt/kmd-hotspot/.venv/bin/waitress-serve"; do
  [[ -f "$f" ]] || { echo "Missing installed component: $f" >&2; exit 1; }
done
mkdir -p "$TMP/root/var/lib/kmd-hotspot"; touch "$TMP/root/var/lib/kmd-hotspot/image-preinstalled"
# Record actual bundled package versions and upstream revisions for review.
mkdir -p "$TMP/root/usr/share/kmd-release-inventory"
chroot "$TMP/root" dpkg-query -W -f='${Package}\t${Version}\t${Architecture}\n' > "$TMP/root/usr/share/kmd-release-inventory/os-packages.tsv"
chroot "$TMP/root" /opt/kmd-hotspot/.venv/bin/pip freeze --all > "$TMP/root/usr/share/kmd-release-inventory/python-packages.txt"
for d in "$TMP/root"/usr/local/src/kmd-upstream/*; do
  git -C "$d" rev-parse HEAD | awk -v name="$(basename "$d")" '{print name "\t" $0}'
done > "$TMP/root/usr/share/kmd-release-inventory/radio-revisions.tsv"
# Record source package names and versions, including binary/source version differences.
chroot "$TMP/root" dpkg-query -W -f='${Package}\t${Version}\t${Architecture}\t${source:Package}\t${source:Version}\n' > "$TMP/root/usr/share/kmd-release-inventory/os-source-packages.tsv"
test -s "$TMP/root/usr/share/kmd-release-inventory/os-source-packages.tsv"
# Retain installed package copyright notices and upstream source trees for review.
test -s "$TMP/root/usr/share/kmd-release-inventory/radio-revisions.tsv"
test -d "$TMP/root/usr/share/doc"
# Include original KMD terms and third-party notice in the installed image.
install -m 0644 "$BASE/LICENSE" "$TMP/root/usr/share/kmd-release-inventory/KMD-LICENSE"
install -m 0644 "$BASE/THIRD-PARTY-NOTICES.md" "$TMP/root/usr/share/kmd-release-inventory/THIRD-PARTY-NOTICES.md"
# Collect actual copyright files, dereferencing package documentation symlinks.
find "$TMP/root/usr/share/doc" -mindepth 1 -maxdepth 1 -print0 | while IFS= read -r -d '' doc; do
  if [[ -f "$doc/copyright" ]]; then
    install -D -m 0644 "$doc/copyright" "$TMP/root/usr/share/kmd-release-inventory/os-notices/$(basename "$doc").txt"
  fi
done
find "$TMP/root/opt/kmd-hotspot/.venv" -type f \( -iname 'LICENSE*' -o -iname 'COPYING*' -o -iname 'METADATA' -o -iname 'NOTICE*' \) -print0 | while IFS= read -r -d '' notice; do
  rel="${notice#"$TMP/root/opt/kmd-hotspot/.venv/"}"
  install -D -m 0644 "$notice" "$TMP/root/usr/share/kmd-release-inventory/python-notices/$rel"
done
# Retain the exact RF compilation and installation recipe with the source archives.
install -m 0644 "$BASE/scripts/build-radio-stack.sh" "$TMP/root/usr/share/kmd-release-inventory/radio-source/build-radio-stack.sh"
# Retain configured package repository origins for corresponding-source resolution.
mkdir -p "$TMP/root/usr/share/kmd-release-inventory/apt-origins"
for source in "$TMP/root/etc/apt/sources.list" "$TMP/root/etc/apt/sources.list.d/"*.sources "$TMP/root/etc/apt/sources.list.d/"*.list; do
  [[ -f "$source" ]] || continue
  install -m 0644 "$source" "$TMP/root/usr/share/kmd-release-inventory/apt-origins/$(basename "$source")"
done
# Enable source indexes just for this build, preserving the installed APT configuration.
chroot "$TMP/root" /bin/bash -e <<'SOURCE'
mkdir -p /tmp/kmd-apt
shopt -s nullglob
for file in /etc/apt/sources.list /etc/apt/sources.list.d/*.list; do
  [[ -f "$file" ]] || continue
  sed -nE 's/^[[:space:]]*deb[[:space:]]+/deb-src /p' "$file" >> /tmp/kmd-apt/source.list
done
for file in /etc/apt/sources.list.d/*.sources; do
  sed -E 's/^Types:.*$/Types: deb-src/' "$file" > "/tmp/kmd-apt/$(basename "$file")"
done
export APT_CONFIG=/tmp/kmd-apt.conf
printf 'Dir::Etc::sourcelist "/dev/null";\nDir::Etc::sourceparts "/tmp/kmd-apt";\nDir::State::lists "/tmp/kmd-apt-lists";\n' > "$APT_CONFIG"
mkdir -p /tmp/kmd-apt-lists/partial
apt-get -o APT::Update::Error-Mode=any update
python3 /opt/kmd-build/scripts/source-manifest.py /usr/share/kmd-release-inventory
rm -rf /tmp/kmd-apt /tmp/kmd-apt.conf /tmp/kmd-apt-lists
SOURCE
rm -f "$TMP/root/etc/resolv.conf"
if [[ -e "$TMP/original-resolv.conf" || -L "$TMP/original-resolv.conf" ]]; then
  cp -a "$TMP/original-resolv.conf" "$TMP/root/etc/resolv.conf"
fi
# Verify cloned credentials and machine identity are removed below before finalization.
# Export exact package inventories for independent distribution review when requested.
if [[ -n "${KMD_REVIEW_DIR:-}" ]]; then
  mkdir -p "$KMD_REVIEW_DIR"
  cp -a "$TMP/root/usr/share/kmd-release-inventory/." "$KMD_REVIEW_DIR/"
fi
# Remove cloned session secret before distribution.
rm -f "$TMP/root/var/lib/kmd-hotspot/session.key"
# Do not distribute cloned machine identity or SSH host keys.
truncate -s 0 "$TMP/root/etc/machine-id"
if [[ -f "$TMP/root/var/lib/dbus/machine-id" && ! -L "$TMP/root/var/lib/dbus/machine-id" ]]; then rm -f "$TMP/root/var/lib/dbus/machine-id"; fi
rm -f "$TMP/root"/etc/ssh/ssh_host_*_key "$TMP/root"/etc/ssh/ssh_host_*_key.pub
# SSH remains disabled in the distributed image; local administrators may enable it after provisioning unique keys.
for unit in ssh.service ssh.socket; do
  if chroot "$TMP/root" systemctl cat "$unit" >/dev/null 2>&1; then
    chroot "$TMP/root" systemctl disable "$unit"
    if chroot "$TMP/root" systemctl is-enabled --quiet "$unit"; then exit 1; fi
  fi
done
rm -f "$TMP/root/var/lib/systemd/random-seed"
rm -rf "$TMP/root/opt/kmd-build"
test ! -e "$TMP/root/var/lib/kmd-hotspot/session.key"
test ! -s "$TMP/root/etc/machine-id"
test ! -e "$TMP/root/var/lib/systemd/random-seed"
if compgen -G "$TMP/root/etc/ssh/ssh_host_*_key" >/dev/null; then exit 1; fi
sync
# Finalize explicitly; any failure prevents publication.
for ((i=${#MOUNTS[@]}-1;i>=0;i--)); do
  umount "${MOUNTS[i]}"
done
MOUNTS=()
e2fsck -f -p "${LOOP}p2" || test "$?" -eq 1
e2fsck -f -n "${LOOP}p2"
fsck.fat -n "${LOOP}p1"
blockdev --flushbufs "$LOOP"
losetup -d "$LOOP"
udevadm settle
test -z "$(losetup -j "$DST")"
sync
SUCCESS=1
# Explicitly mark image as provisioned but not hardware-certified.
echo "Preinstalled image created: $DST"
echo 'Flash the .img with balenaEtcher; boot only on compatible Raspberry Pi hardware.'
echo 'Core RF executables are installed; hardware modem firmware, wiring, configuration, and physical boot/RF tests are still required.'

#!/usr/bin/env bash
set -euo pipefail
if (( EUID != 0 )); then echo 'Run with sudo: sudo bash scripts/install.sh' >&2; exit 1; fi
if [[ ! -f kmd/web.py ]]; then echo 'Run from the extracted KMD release directory' >&2; exit 1; fi
# A chrooted image build has no running target systemd; querying service state there
# can return an error that incorrectly looks like an active MMDVM controller.
# Keep the protection when installing on a live Raspberry Pi.
if [[ "${KMD_IMAGE_BUILD:-0}" != "1" ]]; then
  if systemctl is-active --quiet mmdvmhost.service || systemctl is-active --quiet pistar-mmdvmhost.service; then
    echo 'Existing Pi-Star/MMDVMHost appears active. Do not install a second controller on the same modem.' >&2
    exit 1
  fi
fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3 python3-venv python3-pip nginx avahi-daemon alsa-utils sudo espeak ffmpeg iproute2 network-manager dnsmasq-base python3-luma.oled python3-smbus2
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3,9))'; then
  echo 'Python 3.9+ required. Use a supported 32-bit Raspberry Pi OS on older ARM boards.' >&2; exit 1
fi
if ! id kmd >/dev/null 2>&1; then useradd --system --create-home --home-dir /var/lib/kmd-hotspot --shell /usr/sbin/nologin kmd; fi
usermod -aG dialout,audio kmd
if getent group i2c >/dev/null; then usermod -aG i2c kmd; fi
if [[ -f /boot/firmware/config.txt ]] && ! grep -qx 'dtparam=i2c_arm=on' /boot/firmware/config.txt; then
  printf '\n[all]\ndtparam=i2c_arm=on\n' >> /boot/firmware/config.txt
fi
install -d -m 0750 -o root -g kmd /etc/kmd-hotspot
install -d -m 0700 -o kmd -g kmd /var/lib/kmd-hotspot
install -d -m 0700 -o kmd -g kmd /var/lib/kmd-hotspot/dstar-hosts
install -d -m 0750 -o root -g kmd /etc/kmd-hotspot/dstar-hosts
python3 scripts/install-directories.py /etc/kmd-hotspot
install -d -m 0755 -o root -g root /opt/kmd-hotspot
cp -a kmd templates static app.py requirements.txt /opt/kmd-hotspot/
chown -R root:root /opt/kmd-hotspot
python3 -m venv /opt/kmd-hotspot/.venv
/opt/kmd-hotspot/.venv/bin/pip install --no-cache-dir -r /opt/kmd-hotspot/requirements.txt
if [[ ! -f /var/lib/kmd-hotspot/session.key ]]; then
  /opt/kmd-hotspot/.venv/bin/python -c 'import secrets; print(secrets.token_hex(32))' > /var/lib/kmd-hotspot/session.key
  chown kmd:kmd /var/lib/kmd-hotspot/session.key
  chmod 0600 /var/lib/kmd-hotspot/session.key
fi
cat > /usr/local/sbin/kmd-radioctl <<'WRAPPER'
#!/bin/sh
cd /opt/kmd-hotspot || exit 1
exec /opt/kmd-hotspot/.venv/bin/python -m kmd.radioctl "$@"
WRAPPER
chmod 0755 /usr/local/sbin/kmd-radioctl
chown root:root /usr/local/sbin/kmd-radioctl
cat > /etc/sudoers.d/kmd-hotspot <<'SUDOERS'
Defaults:kmd env_reset
kmd ALL=(root) NOPASSWD: /usr/local/sbin/kmd-radioctl
SUDOERS
chmod 0440 /etc/sudoers.d/kmd-hotspot
visudo -cf /etc/sudoers.d/kmd-hotspot
cp systemd/kmd-*.service systemd/kmd-*.timer /etc/systemd/system/
install -m 0755 scripts/wifi-fallback.sh /usr/local/sbin/kmd-wifi-fallback
install -m 0755 scripts/kmd-diagnostics.py /usr/local/sbin/kmd-diagnostics.py
cat > /etc/nginx/sites-available/kmd-hotspot <<'NGINX'
server {
    listen 80 default_server;
    server_name kmdhotspot kmdhotspot.local pi-star pi-star.local _;
    client_max_body_size 32k;
    add_header X-Content-Type-Options nosniff always;
    location / {
        # Default dashboard access is limited to local/private IPv4 networks.
        # Administrators may explicitly configure other trusted subnets.
        allow 127.0.0.1;
        allow 10.0.0.0/8;
        allow 172.16.0.0/12;
        allow 192.168.0.0/16;
        allow 169.254.0.0/16;
        deny all;
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
NGINX
rm -f /etc/nginx/sites-enabled/default
ln -sfn /etc/nginx/sites-available/kmd-hotspot /etc/nginx/sites-enabled/kmd-hotspot
nginx -t
if [[ "${KMD_IMAGE_BUILD:-0}" == "1" ]]; then
  echo pi-star > /etc/hostname
  sed -i '/^127\.0\.1\.1[[:space:]]/d' /etc/hosts
  printf '127.0.1.1\tpi-star\n' >> /etc/hosts
else
  hostnamectl set-hostname kmdhotspot
  sed -i "s/\bpi-star\b/kmdhotspot/g" /etc/hosts || true
fi
# Lower dashboard thread count on memory-constrained boards; RF services remain independent.
if /opt/kmd-hotspot/.venv/bin/python -c 'from kmd.compat import host_profile; import sys; sys.exit(not host_profile()["legacy"])' ; then
  install -d /etc/systemd/system/kmd-dashboard.service.d
  cat > /etc/systemd/system/kmd-dashboard.service.d/legacy.conf <<'LEGACY'
[Service]
ExecStart=
ExecStart=/opt/kmd-hotspot/.venv/bin/waitress-serve --threads=2 --host=127.0.0.1 --port=8080 app:app
LEGACY
else
  rm -f /etc/systemd/system/kmd-dashboard.service.d/legacy.conf
fi
if [[ "${KMD_IMAGE_BUILD:-0}" == "1" ]]; then
  systemctl enable NetworkManager avahi-daemon nginx kmd-dashboard.service kmd-display.service kmd-wifi-fallback.timer kmd-diagnostics.timer
else
  systemctl daemon-reload
  systemctl enable --now avahi-daemon nginx kmd-dashboard.service kmd-display.service kmd-wifi-fallback.timer kmd-diagnostics.timer
  systemctl reload nginx
fi
printf '\nKMD dashboard installed. Open http://kmdhotspot.local/ on your trusted LAN.\n'
printf 'Initial username pi-star; initial password raspberry. CHANGE IT IMMEDIATELY.\n'
printf 'Next: run sudo bash scripts/build-radio-stack.sh to build the upstream MMDVM programs.\n'
printf 'Configure your callsign, modem port, registered DMR ID, network master credentials and talkgroup routes before Apply.\n'

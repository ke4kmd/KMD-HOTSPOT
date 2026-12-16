# KMD Hotspot OS v6.0.8 BETA

KMD Hotspot OS is the Raspberry Pi operating system for KMD multimode hotspots. On small hotspot displays, the product name is shortened to KMD Hotspot.

## Current public beta: installation and testing

Download the [v6.0.8 BETA release](https://github.com/ke4kmd/KMD-HOTSPOT/releases/tag/v6.0.8-beta). Select the preinstalled 32-bit or 64-bit image appropriate for your Raspberry Pi and its matching checksum file. Verify the SHA-256 of the compressed image, back up your existing SD card, then flash the .img.xz with balenaEtcher and complete its validation. The images include Raspberry Pi OS, KMD and the core radio executables; hardware configuration is still required.

Connect Ethernet to a DHCP router. Try http://pi-star.local/ or http://kmdhotspot.local/; use the DHCP-assigned IP address if neither resolves. For the 2.4 GHz setup AP, place a unique password (12–63 letters, digits, underscores or hyphens) in kmd-setup-password.txt on the boot partition before powering up. Join KMD-HOTSPOT and open http://192.168.50.1/. Initial dashboard credentials are pi-star / raspberry; change the password immediately. Keep the dashboard on a trusted LAN and do not expose it to the internet.

The release includes an illustrated manual, cumulative PDF README, checksums and corresponding-source archives. Automated build verification is not physical hardware certification. Test boot, Wi-Fi, Ethernet, modem configuration and RF on your exact board before relying on it. Do not use this beta for critical emergency communications. PebbleHost relay setup remains deferred.

## Historical documentation (not current installation instructions)

The following cumulative sections preserve previous release states and limitations. Statements about earlier publication restrictions, missing images and installation procedures refer to those historical versions, not the current public beta.

# KMD HOTSPOT SOFTWARE v6.0.7 BETA

Sign in to view the station Dashboard. Open Configuration for DMR servers, SSID and Save and Apply. Use Bridging for routes and gateway destinations, Global Live for relay presence, and Admin for network setup and diagnostics. Compatible SSD1306 displays default to on at boot. Global Live requires a configured HTTPS relay. PebbleHost setup is deferred.

# v6.0.6 Public Beta candidate

Adds browser-local dashboard color schemes, custom color pickers, contrast validation and restore/cancel controls. Appearance settings do not alter RF settings. Public distribution remains blocked pending security and redistribution review. Automated tests and new image builds must pass. Physical flashing, boot and RF operation are not certified. Historical documentation below retains its original version labels. Live callbook lookup, network metadata, full offline flags, digital vocoder integration, packet recovery, Wi-Fi setup UI and diagnostic receiver remain incomplete.

## Installing the v6.0.6 BETA

Open the v6.0.6-beta release assets. Select the 32-bit or 64-bit .img.xz for your Pi and the matching SHA256SUMS file. Compare the SHA-256 of the compressed download, then flash it directly with balenaEtcher and complete validation. Both images contain the operating system, dashboard and core radio executables. Back up the SD card before flashing.

Connect Ethernet to a DHCP router and open http://pi-star.local/ or the address your router assigned. For 2.4 GHz Wi-Fi setup, put a unique password (12–63 letters, digits, underscores or hyphens) in kmd-setup-password.txt on the boot partition before powering up. Join KMD-HOTSPOT with that password and open http://192.168.50.1/ . Sign in as pi-star with the initial dashboard password raspberry. Set a personal dashboard password and sign in again before configuring the hotspot.

KMD-source-index.zip lists source versions and SHA-256 digests by architecture. Unzip the numbered source volumes for the archives referenced by that index. The two flashable images and three documentation files are separate downloads. Physical Pi/MMDVM compatibility, RF behavior and Wi-Fi operation require community testing.

# v6.0.5 Public Beta — release preparation

Community testers perform physical flashing, boot, Wi-Fi and RF validation. Automated image integrity checks remain required. Back up existing cards; do not rely on this beta for emergency communications. LAN only; change default credentials immediately.

Implemented or partial: responsive station popup with local metadata and external callbook links; country flags and filtering; connection labels when verified metadata is available; image verification; experimental PCM enhancement; opt-in diagnostic collector and Wi-Fi fallback foundation.

Not complete: live RadioID/HamQTH retrieval, network-specific device metadata ingestion, full offline flags, live vocoder/audio processing and packet-loss recovery, complete Wi-Fi setup UI, diagnostic receiver and full hardware compatibility checks. Physical testing and new build results are not yet available.

Redistribution approval requires an inventory of bundled software, applicable notices, corresponding source where required, and review of network/database terms. Do not assume the prior source-only archive licensing statement applies to preinstalled images. Security review must include unique per-device session keys, default credentials, service exposure and diagnostic consent.

## Cumulative historical README

# KMD HOTSPOT SOFTWARE v6.0.2 — RF Image Integration Patch

The preinstalled image builder now builds the core MMDVM-Host, DMRGateway, YSFGateway, P25Gateway and NXDNGateway executables **inside the target image during construction**. If compilation or verification fails, the builder exits with an error. The optional DAPNETGateway is excluded from the mandatory core build because it requires separate upstream verification.

**This is not a tested, downloadable ready-to-flash image.** To create one, run `sudo bash scripts/build-preinstalled-sd-image.sh BASE_PI_OS.img KMD-READY.img` on Linux with root privileges, internet, ARM-compatible chroot/binfmt support and an expanded base image with at least 1.8 GiB free. The output is an `.img` file only if provisioning completes. No image has been built or boot-tested in this environment.

**Hardware setup still required:** MMDVM modem firmware and pinout, modem serial port, callsign, DMR ID, network credentials, radio frequency and TX/RX calibration. Do not transmit until configured and tested. Older Pi models may require a suitable 32-bit OS and upstream packages that still compile for their CPU.

The display and Global Live functionality is unchanged. See previous version history below.

# KMD HOTSPOT SOFTWARE v6.0 — Preinstalled Image Builder

# KMD HOTSPOT SOFTWARE v5.8 — SD image and optional hotspot display

**Important:** A ZIP archive cannot be flashed as a bootable image. Use a Raspberry Pi OS image matching your board. `scripts/build-bootable-sd-image.sh` accepts an existing bootable `.img` and adds a KMD installer to its FAT boot partition. It does **not** fully preinstall KMD or build a ready-to-use appliance; on-device install requires network access and additional radio stack installation. No `.img` is bundled with this ZIP. Do not overwrite your working Pi-Star SD card without a backup.

**Hotspot screen:** The new Hotspot Screen / Display section saves screen enable, driver and rotation (0, 90, 180, 270 degrees). Optional supported examples: SSD1306 128×64 I²C monochrome OLED, ST7789 240×240 SPI color TFT. Run `sudo bash scripts/install-display.sh` on a Pi after installing the dashboard and enabling I²C/SPI. Board pinouts, controllers and driver behavior vary; check wiring, power and compatibility first. Not all Pi-Star boards have screens or exposed display buses.

The display shows software version, selected mode, and a recent keyed-up callsign **only when local logs provide it**. Country metadata is not reliably present in local MMDVM logs. v5.8 shows country text if supplied, but **does not yet render graphical flag icons**, and color TFT support is unverified on real hardware. A separate country metadata provider and verified flag artwork are required to fulfill that part. The dashboard and RF service remain independent of screen failures.

**Backward compatibility:** Displays default OFF. No new dependency is installed unless the user opts in; old headless boards continue to run. Python 3.9+ remains required for the dashboard. Test with your exact Pi and screen model.

# KMD HOTSPOT SOFTWARE v5.8

Wired Ethernet support and monitoring; dark gray and neon blue interface. Previous backend limitations remain.

## Cumulative documentation

# KMD HOTSPOT SOFTWARE 4.5

Historical sections below describe earlier releases; see v4.5 at the end for current additions and limitations.

**Raspberry Pi MMDVM hotspot dashboard with real systemd/INI integration.** Blue-themed local web interface; supported gateway management, multi-network DMR talkgroup routing and optional *analog-audio* DTMF server switching.

> **Release status: hardware-integration beta.** The Python configuration renderer and web UI are implemented, and unit tests are included, but the included binaries are not supplied, and actual over-the-air operation has **not** been tested on a Raspberry Pi or MMDVM HAT in this environment. The installation and upstream builds must be completed on your Raspberry Pi. Do not confuse multi-network DMR routing with audio bridging/fanout or cross-mode transcoding.

## What actually works in this release

| Feature | Implementation | Limitations |
|---|---|---|
| MMDVM RF modem | Writes a real `MMDVM-Host.ini` and starts `MMDVM-Host` using systemd | Requires compatible modem firmware, serial port and native binary |
| DMR | MMDVM-Host → local DMRGateway → up to five configured DMR masters | User supplies hostname, port, credentials and route rules |
| TGIF, BrandMeister, DMR+, FreeDMR, MARC, HBLink, custom | Offline master directory with hostname and UDP port, plus manual entry | Use an operator-provided address for private or unlisted masters. Optional two-digit hotspot SSID is appended to your seven-digit DMR ID for that server. Save stores a profile; Save & Apply also restarts the radio services |
| Multi-network DMR routing | Generates `TGRewriteN` rules for each profile and distinct RF talkgroup/slot | No duplicate RF TG on same slot; **not** audio fanout to multiple servers |
| YSF / FCS | Generates YSFGateway settings and reflector startup | Must supply trusted `YSFHosts.json` / `FCSRooms.txt`; reflector must exist |
| P25 / NXDN | Generates gateway settings and static reflector IDs | Must supply valid gateway host directories |
| D-Star | Mode listed but application blocks Apply if enabled | D-Star gateway setup not implemented; avoids false promise |
| POCSAG / FM | MMDVM-Host mode flags | Network gateways not configured; board must support mode |
| DTMF | Pure-Python Goertzel decoder of *analog* ALSA audio, 3 digits, rate limit, network switch | Needs demodulated audio input, `arecord` and opt-in; **does not decode digital DMR/YSF RF frames** |
| Local dashboard | Authenticated Flask/Waitress via nginx at `pi-star.local` | `http://pi-star/` depends on LAN name resolution; trusted LAN only |

**Not included:** M17, AllStarLink, EchoLink, cross-mode vocoder/transcoding, universal server directory, audio bridging to multiple unrelated networks, verified support for every Pi/HAT/firmware combination. One simplex hotspot has a single RF transmit path and cannot transmit multiple independent conversations simultaneously.

## Requirements

- Raspberry Pi running a maintained Raspberry Pi OS (Debian-based), Python 3.9+ (3.11+ recommended), systemd, network access and adequate SD/storage. Older Pi Zero/Pi 1 models may build slowly or need a legacy OS/toolchain; they are **not hardware-validated**.
- Compatible, correctly flashed MMDVM_HS or similar modem/HAT (UART or USB serial); board must support the desired digital modes. Current renderer uses **UART serial** and simplex (`Duplex=0`), not UDP or I²C modem profiles.
- Valid amateur license, authorized frequencies and registered DMR/hotspot ID where required.
- Server account credentials from each network; obey network routing/bridging policies.
- Fresh Raspberry Pi OS installation strongly recommended. **Do not install over Pi-Star/WPSD** or run two MMDVMHost instances against one modem.

## Installation on the Raspberry Pi

Copy and extract `kmd-hotspot-v2.zip` onto the Pi. From the extracted directory:

```bash
sudo bash scripts/install.sh
sudo bash scripts/build-radio-stack.sh
```

The first command installs the dashboard, local nginx proxy, avahi, restricted `kmd` user, service units, sudoers helper and dependencies. It sets the hostname to `pi-star` (this may disrupt existing LAN settings). The second command clones and compiles the upstream G4KLX MMDVM-Host, DMRGateway, YSFClients, P25Clients and NXDNClients from GitHub and installs their native executables. **Review upstream sources/commits before using the builder in a production installation.** Internet is required; compiler dependencies can change upstream.

The gateway host directories are **not** bundled. If you enable YSF/P25/NXDN, obtain current host files from trusted sources and place them as needed in `/etc/kmd-hotspot/`, readable by group `kmd` (e.g. mode `0640`). The generator expects `YSFHosts.json`, `FCSRooms.txt`, `P25Hosts.json`, `NXDNHosts.json`; optional private P25/NXDN `.txt` files are also referenced. Check the gateway's upstream format and updates.

Open **http://pi-star.local/** on the same LAN (or `http://<Pi-IP>/`). Bare `http://pi-star/` works only if your network resolves that name.

**Initial username:** `pi-star`  
**Initial password:** `raspberry`  
You must change the password to 12+ characters before applying radio settings. Avoid exposing HTTP credentials on untrusted Wi-Fi. Add HTTPS and/or VPN for remote administration; do **not** port-forward the dashboard.

## First-time configuration

1. Change the initial dashboard password.
2. Enter your licensed callsign, registered DMR ID, RX/TX frequency in MHz, modem serial port (e.g. `/dev/ttyAMA0` or `/dev/ttyACM0`) and enabled radio modes. Check your hardware and local band plan; the software does not know your licensing or local regulations.
3. Add a DMR server profile, using your provider's actual master hostname, UDP port and hotspot password. You can add up to five profiles and enable multiple simultaneously.
4. Add at least one DMR routing rule (e.g. RF TG 47502 → network TG 47502, slot 2). If routing multiple networks, choose **distinct RF TGs** per slot to prevent ambiguous dispatch.
5. For YSF/P25/NXDN, add valid gateway reflector selections and their hosts directories.
6. Click **Apply configuration & restart radio stack**. This writes the real `.ini` files under `/etc/kmd-hotspot/`, restarts the selected gateway daemons and MMDVM-Host, then checks that they stay active. View logs in the dashboard if a service fails.
7. Test on a dummy load or with permitted low-power operation, and verify the network actually connects. Check hardware TX/RX calibration before transmitting.

### DTMF switching

Add a unique three-digit code to each DMR profile (e.g. 101, 102). Connect a demodulated **analog FM receiver audio output** to an ALSA-compatible capture input on the Pi. Enter its ALSA device name, enable DTMF in the dashboard, then Apply. The `kmd-dtmf` service uses `arecord` and a Goertzel decoder. Each code selects one DMR profile and restarts the stack; switching is intentionally not seamless. It requires a gap between repeated digits, ignores unknown codes and rate-limits switching. **An MMDVM digital hotspot by itself cannot detect DTMF on DMR digital voice frames using this listener.** Never rely on three digits as authentication; use this only on a trusted, controlled audio path.

### Logs and diagnostics

```bash
sudo systemctl status kmd-dashboard kmd-mmdvmhost kmd-dmrgateway
sudo journalctl -u kmd-mmdvmhost -n 100 --no-pager
sudo journalctl -u kmd-dmrgateway -n 100 --no-pager
sudo -u kmd sudo -n /usr/local/sbin/kmd-radioctl status
```

### Security and safety architecture

The dashboard runs as unprivileged `kmd` on `127.0.0.1:8080`, with nginx serving the LAN. Passwords are hashed with Werkzeug; session key is stored with mode `0600`. All POST/DELETE endpoints enforce a session CSRF token. The dashboard cannot directly invoke shell commands: it can call only a root-owned `kmd-radioctl` helper with fixed `apply`, `status`, and allowlisted `logs` operations. The helper validates settings, writes only fixed `.ini` filenames, and controls only fixed systemd units. A basic login attempt throttle is included; it resets on web process restart. This is a LAN beta, **not** a hardened internet-facing service.

The generated INI files contain DMR server passwords and are root-owned, group-readable by `kmd` (0640); settings are owned by `kmd` (0600). Back up `/var/lib/kmd-hotspot/` and `/etc/kmd-hotspot/` securely. Upgrades are manual; installer does not manage database migrations.

### Testing on a development machine (no radio)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

The test suite checks config validation, real gateway INI rendering, DTMF tone detection and dashboard authentication/CSRF. These are **not** RF hardware tests. In the packaging environment, the INI renderer, config validation and DTMF logic were checked with dependency shims; the full Flask tests require installing the requirements on the target machine.

## Upstream software / documentation

- MMDVM-Host: https://github.com/g4klx/MMDVM-Host
- DMRGateway: https://github.com/g4klx/DMRGateway
- YSFClients: https://github.com/g4klx/YSFClients
- P25Clients: https://github.com/g4klx/P25Clients
- NXDNClients: https://github.com/g4klx/NXDNClients

The upstream C++ programs are **not redistributed in this archive**; the optional build script downloads them from their authors. Respect their licenses and network operator terms.

## Version 2.1 — Analog PCM and 1200-baud signaling (experimental)

The dashboard now stores analog ALSA input, gain, external PCM-vocoder adapter selection,
external-gateway target, and 1200-baud ID WAV settings. This is **not** an operational
analog-to-DMR/YSF/P25/NXDN bridge. A mode-specific encoder/decoder (possibly proprietary
or hardware licensed), network/RF transport, squelch/COS and PTT integration, and
feedback/loop prevention are still required. The `external-pcm` selection is a
configuration placeholder, **not a bundled vocoder**.

A functioning analog PCM capture utility is included:

```bash
sudo apt install alsa-utils
python3 -m kmd.analog capture --device plughw:1,0 --gain 1.0 > capture.raw
```

This outputs raw signed little-endian PCM16 mono at 8000 samples/sec. Pipe the
output to a separately installed, compatible digital gateway/vocoder. It does not
transmit or control PTT. Test capture with a dummy load and avoid RF feedback.

For **MDC-1200**, **BDC1200**, or custom key-up signaling, obtain a genuine,
compatible recorded WAV from your own radio or a licensed encoder. Do not assume
BDC1200 and MDC-1200 are identical. Convert the audio to mono signed 16-bit PCM,
8000 Hz, 2 seconds maximum, and place it under
`/var/lib/kmd-hotspot/id-tones/` (create the directory as administrator).

```bash
python3 -m kmd.analog verify-id --wav /var/lib/kmd-hotspot/id-tones/id.wav
python3 -m kmd.analog emit-id --wav /var/lib/kmd-hotspot/id-tones/id.wav > burst.raw
```

`emit-id` outputs PCM only. A radio-specific external PTT controller must key the
transmitter, wait the configured lead time, play the burst, and handle voice audio.
The dashboard does **not** automatically inject this burst on RF PTT. Ensure the
signal complies with applicable identification and licensing rules; a data burst
is not necessarily a legal station identification.

For older saved settings, the new fields are optional and have safe defaults.


## Version 2.3 — SD-card installation and cellular phone hotspot Wi-Fi

**SD-card installation:** This distribution is a source/install bundle, **not a standalone bootable `.img`**. Use Raspberry Pi Imager to flash a compatible official Raspberry Pi OS image to a microSD card. In Imager's OS customization, configure a unique OS user/password, enable SSH (prefer public-key authentication), set Wi-Fi credentials for your phone's hotspot if desired, and select the right Wi-Fi regulatory country. Insert the card, boot the Pi, and copy/extract this project onto it. From the project directory run:

```bash
sudo bash scripts/install-from-sd.sh
sudo bash scripts/build-radio-stack.sh
```

You may also connect the Pi to a phone hotspot *after* booting. Enable **Personal Hotspot / Mobile Hotspot** on the phone, ensure the phone allows Wi-Fi tethering and cellular data, then run:

```bash
sudo bash scripts/wifi-connect.sh --scan
sudo bash scripts/wifi-connect.sh 'Exact phone hotspot SSID'
bash scripts/wifi-status.sh
```

The password is prompted without command-line exposure. NetworkManager saves the connection with autoconnect enabled. The phone must keep hotspot enabled, within range, with an active data plan. Some phones turn the hotspot off when idle; some networks use client isolation. Try `http://pi-star.local/` from a device on the **same phone hotspot Wi-Fi**, or use the Pi's IP address. `.local` discovery can fail on tethered networks; the dashboard is not exposed to the public internet by these scripts. The Pi uses cellular data **through the phone's Wi-Fi hotspot**; it does not contain its own cellular modem.

**Compatibility:** Raspberry Pi models with built-in Wi-Fi (Pi 3, Pi 4, Pi 5, Zero W, Zero 2 W and supported variants) or supported USB Wi-Fi adapters can use this approach. Older Pi boards need a compatible USB Wi-Fi adapter and may require an older OS or toolchain; not all combinations have been tested. Raspberry Pi OS Lite 64-bit is preferred on supported 64-bit boards. Do not install this controller over an existing Pi-Star/WPSD image.

**Security:** The dashboard's initial `pi-star` / `raspberry` credentials are insecure; change them immediately on a trusted network. Never expose port 80 to the internet. A phone hotspot does not guarantee secure local traffic. Avoid running both the Pi's Wi-Fi access-point mode and its phone-hotspot client mode on the same single Wi-Fi radio without tested hardware support. Use a second Wi-Fi adapter if you need both concurrently.

**Image-builder note:** To distribute a truly flash-ready custom `.img`, build a derivative Raspberry Pi OS image with a supported image-building pipeline (e.g. pi-gen) on an appropriate Linux host, installing this bundle during the image build. This package does not claim to contain such an image.


## Version 2.4 — Board discovery and full-screen Monitor

- The **Monitor** navigation tab opens a full-width activity table with a browser full-screen button, filters, and a 5-second refresh toggle.
- The authenticated `GET /api/hardware` endpoint enumerates attached USB/UART serial devices and attempts model classification from OS-reported device descriptors. The currently configured serial port is highlighted. Some GPIO hats cannot be uniquely identified from Linux device descriptors.
- The authenticated `GET /api/monitor` endpoint reads up to 300 recent MMDVMHost journal lines and parses supported activity formats. Set `KMD_MONITOR_LOG=/var/log/your-mmdvm.log` to read a log file instead (the service user must have read access). Other MMDVMHost log variants may require additional parsers.
- First name, country flag, device type, audio level, and remote RF signal are **not fabricated**. They display as unavailable unless a verified source/instrumentation is implemented. RSSI is local received RF only, when included in a matching log line.
- This is not a network-wide connected-station roster: a gateway/network API would be required for that, and support varies by provider.
- For full monitoring from systemd journal, ensure the dashboard service account has narrowly scoped journal read access, or configure a readable MMDVM log file. Do not grant unrestricted root access.
- No transmit, RF, or gateway routing behavior was modified in this release.

## v2.5 S-meter display
The Monitor signal column now shows the available local RSSI in dBm alongside an approximate S-meter value, capped at **S9+40**. Reference: S9 = -73 dBm; below S9 each S-unit represents 6 dB; above S9 values display in 10 dB increments. This convention is a display approximation, not an MMDVM board calibration. Remote/network station signal strength remains unavailable unless separately reported by a trustworthy provider.


## v2.6 monitor signal widget
The Monitor table now renders a live signal bar with numeric local RSSI in dBm and an approximate S-meter value capped at S9+40. Unavailable RSSI displays `Not available`. Values come only from the existing `/api/monitor` local RF log parser, not remote stations. Bar colors indicate relative signal strength, **not** audio quality. No calibrated S-meter accuracy is claimed.


### v2.7 Monitor active-transmitter behavior
The Monitor retains the last observed transmission for each callsign/mode/talkgroup. Only the most recently observed, timestamped transmission within an eight-second window is marked ON AIR and given a moving S-meter bar. Inactive rows keep their last dBm/S-unit text but have no active meter bar. Explicit end-of-transmission messages clear the active indicator. This is a conservative best-effort inference from MMDVMHost journal timestamps, **not a verified real-time PTT state**. Network-wide activity is not available without network provider APIs.


### v2.8 Possible doubling indicators
Monitor highlights **POSSIBLE DOUBLE** alongside callsigns when two distinct timestamped start records overlap on the same mode and talkgroup/reflector with no intervening end record. The names remain in the history after the activity window expires, but the warning clears. This is a best-effort diagnostic, **not a reliable collision detector**: MMDVM logs may serialize traffic, omit concurrent signals, or include network events. Confirmed RF doubling requires modem-specific collision/BER telemetry or multiple synchronized receivers.

## Version 2.9: Flashing doubling rows
The Monitor highlights the **entire row** of each station flagged `possible_double` with a red/amber flashing background. It retains the callsign and the suspected overlapping station name. The warning clears when the live monitor data clears the flag. For accessibility, users requesting reduced motion see a steady amber highlight instead. This is inferred from available logs, not definitive RF collision detection.

## v3.0 duplex and BER
Dashboard controls General Duplex and DMRGateway duplex metadata, and modem RX/TX offsets in Hz. Duplex requires separate frequencies and verified dual RF hardware. Monitor shows explicitly logged BER percentages and nonnegative RSSI drop relative to a user-measured reference, not path loss. Missing measurements remain unavailable. The calibration assistant automatically chooses the lowest median BER from user-supplied controlled RX offset measurements, preferring the current offset on ties. It does not perform an autonomous RF sweep, alter live offsets, tune TX, or guarantee 0% BER. Save and Apply manually in maintenance. Actual firmware and log formats require verification. No new flashable image is included.

## v3.1 Automatic live RX calibration (experimental)
Install using existing installer to register the new service. Apply saved DMR-only settings first. In Radio & MMDVM modem, enter your own test radio callsign or registered numeric DMR ID as it appears in the host log, choose slot, and start. Repeat brief RF transmissions at each offset until three completed summaries are captured. Use a controlled test setup and legal frequencies. The worker disconnects network audio, restarts MMDVMHost for each bounded RX offset (±500 Hz around current, absolute ±3000 Hz), compares median BER, verifies the winner using three fresh summaries, and automatically applies it if improvement is reproduced. Zero is a target, not a guarantee. Cancel, timeouts or errors restore the original INI; service stop recovery handles interrupted runs. A hard power loss may leave a pending backup; before restoring service run `sudo /opt/kmd-hotspot/.venv/bin/python -m kmd.autocal recover` from `/opt/kmd-hotspot`. The override persists for identical generated RF configuration; changed configuration invalidates it. The manual RX field remains the configured baseline; actual applied offset appears in calibration status. To clear override, remove `/etc/kmd-hotspot/autocal-offset.json` as root and Apply. Never calibrate during normal traffic. Only supported DMR RF end-summary log format is recognized. No TX calibration, no unattended optimization on public talkgroups, and no physical hardware validation. Existing dashboard sudo helper required relaxing NoNewPrivileges and ProtectSystem in the dashboard systemd unit; use on trusted LAN only. The helper remains allowlisted, but this reduces sandboxing.

## v3.2 TX calibration
External calibrated DMR receiver required. Use a controlled authorized RF test setup, manually sweep TX offsets using Save/Apply and record at least three independent receiver BER readings per offset. Restore the original baseline using Save/Apply, enter the readings and baseline under TX calibration, calculate and apply. The assistant selects the lowest median BER (minimum improvement 0.1 percentage point), applies the TX offset with the existing calibration lock and rolls back on service restart failure. RX offset is preserved; both offsets persist for an unchanged generated configuration. Retest TX BER independently after applying; no built-in TX stimulus, automatic feedback, or RF verification is provided. Configuration changes invalidate the saved override. Zero BER is a target, not a guarantee.

## v3.3 automatic TX measurement integration

Automatic operator-started TX sweep and verification require a separately installed hardware-specific adapter at `/usr/local/sbin/kmd-tx-measure` (root-owned, executable, not group/world writable). No receiver driver or automatic test waveform generator is bundled. The adapter receives one JSON request on stdin with nonce, offset (Hz), isolated MMDVMHost config path and bursts=3. With MMDVMHost stopped, it must configure the modem using that file, generate three controlled DMR test bursts and independently measure their BER, stop transmitting and release the modem before returning JSON on stdout: `{"nonce":"<request nonce>","offset":0,"ber":[0.1,0.2,0.1]}`. Offset must echo request. Ensure hardware watchdog and fail-safe unkey on termination, timeout or failure; use an attenuated isolated RF setup. Adapter must not forward network traffic. Each call has a 45-second timeout. Never substitute RX BER or fabricated readings. Adapter must be installed by a trusted administrator, not uploaded via dashboard. The engine selects and verifies the best measured offset, restores configuration on failure and preserves RX offset. Use existing calibration status display. No unattended operation during QSOs. Hardware validation required.

## v3.4 destination prefixes
DMR profiles now accept administrator-configured RF and server destination decimal prefixes. New automatic routes take one regular talkgroup number; the backend builds TGRewrite entries. Leave RF prefix blank if radios use ordinary talkgroup numbers; a configured RF prefix requires that on-air destination in the radio codeplug. Existing explicit routes are unchanged. P25/NXDN static lists support optional destination prefixes with range validation. Prefixes are not universally assigned by network name and must match the actual provider configuration; blank is the default. YSF/FCS still requires the installed gateway directory naming format, and D-Star gateway remains external. No over-the-air destination switching implementation is added. AmComm is now a selectable DMR network type. Example: server prefix 2 and regular TG 47502 yields network TG 247502 (illustration, not a provider-specific rule).

## v3.5 gateway compatibility
FCS startup accepts a numeric combined server/room identifier, padded to five digits and prefixed with FCS (00120 -> FCS00120). YSF still accepts the directory name. D-Star no longer blocks Apply: it enables the MMDVMHost D-Star UDP interface using the selected module and gateway address (port 20010, local port 20011). Install and configure a compatible D-Star gateway independently before enabling; this release does not install it, validate connectivity or control REF/XRF/DCS/XLX linking. P25/NXDN and DMR retain their configured prefix rules. FM and POCSAG remain RF-only; cross-mode audio bridging is not implemented. Upstream references: https://github.com/g4klx/YSFClients/blob/master/YSFGateway/YSFGateway.ini and https://github.com/g4klx/MMDVM-Host . Live service and RF interoperability are untested.

## v3.6 external gateway integration
DAPNET paging now has managed service, credentials, explicit paging TX frequency and matched UDP ports. Register a transmitter and use locally authorized frequencies. DStarGateway now has a managed systemd unit and REF/XRF/DCS/XLX startup formatter. Install a compatible upstream DStarGateway binary at /usr/local/bin/DStarGateway and its data at /usr/local/share/dstargateway.d/ before enabling local D-Star; build script currently builds DAPNET but not DStarGateway. Verify upstream CLI and directory formats on the selected release. Remote D-Star remains independently configured. FM networking and cross-mode audio are not implemented. Service active does not establish network login or RF success. No hardware tested. Upstream examples: https://github.com/g4klx/DAPNETGateway and https://github.com/g4klx/DStarGateway .

## v3.7 optional upstream integration
Run the ordinary installer, then `sudo bash scripts/build-radio-stack.sh` and `sudo bash scripts/install-extended-stack.sh` on the Pi. The latter fetches DStarGateway, MMDVM_HS, MMDVM, MMDVM-CrossMode and MMDVM-Transcoder, builds the two host daemons and stages the firmware sources. Internet and upstream dependencies are required; commits are printed, not pinned. Builds were not executed here. Check D-Star host directory and announcement files against the upstream instructions, configure a registered callsign and reflector and Apply. No claim of live interoperability.

POCSAG: use the exact manufacturer-approved MMDVM_HS image for your board revision, oscillator, USB/GPIO and simplex/duplex variant. Full-size MMDVM uses a different firmware tree. Never flash a guessed image; retain the original firmware and recovery method. DVMega is not a generic POCSAG-capable board. Confirm modem capability in host logs, enter authorized paging frequency and registered DAPNET key. Firmware source is fetched on the Pi, not bundled or flashed. 

Cross-mode: upstream initial daemon supports D-Star, DMR, YSF DN and FM with compatible MMDVM-Transcoder hardware. Copy `/etc/kmd-hotspot/CrossMode.example.ini` to `/etc/kmd-hotspot/CrossMode.ini` as root, review every setting against upstream documentation, set ownership root:kmd and mode 0640. Allocate distinct UDP ports, configure the host/gateways to match, obtain permission from both networks, prevent feedback loops and test isolated before `sudo systemctl start kmd-crossmode`. Stop with `sudo systemctl stop kmd-crossmode`. Service is deliberately not enabled by default. P25/NXDN bridging is not implemented here; POCSAG carries messages, not voice. Dashboard displays setup instructions, not live bridge controls. No automatic hardware selection, flashing or network routing reconfiguration is performed.

## v3.8 — optional P25 and NXDN cross-mode engines

The newer MMDVM-CrossMode engine does not yet implement these protocols. This release stages separate engines from https://github.com/juribeparada/MMDVM_CM (amateur/educational use; upstream states commercial use is forbidden). Run `sudo bash scripts/install-p25-nxdn-bridges.sh` after base installation. The installer builds seven upstream engines on the target and copies their example INIs; it does not start them. Build dependencies and architecture compatibility vary by engine; upstream reports Raspberry Pi 2/3/4 support for its ARM vocoder tools, not Pi Zero/1. Builds were not exercised here. Follow each upstream subdirectory README for additional dependencies, lookup data and vocoder requirements.

Use the dashboard bridge dropdown to obtain commands for one engine. Edit its live INI to match your actual local MMDVMHost/gateway endpoints and permitted remote network destination; regular talkgroup IDs should follow that engine's configuration semantics. Do not run two engines binding the same UDP port, or connect a voice path back to itself. Stop any conflicting gateway before testing and restore it after. Test on isolated endpoints with permission before public network use. The service template starts and stops the selected executable; the dashboard does not configure or start it remotely. Direct P25-to-NXDN and D-STAR-to-P25/NXDN bridges are not included. No automatic prefix conversion is implemented inside these external engines. No upstream binaries are bundled. No live transcoding or hardware verification was performed.

## v3.9 experimental paired bridges

Three proposed two-engine paths use a separately configured private DMR master and isolated talkgroup as intermediary: P25-NXDN (DMR2P25 + DMR2NXDN), DSTAR-P25 (MMDVM-CrossMode + DMR2P25), DSTAR-NXDN (MMDVM-CrossMode + DMR2NXDN). These are not native direct codec converters. Install the previous optional upstream stacks, configure both live engine INIs using their upstream examples, assign distinct peer IDs, matching private DMR master credentials and talkgroup, unique local UDP ports, and correct P25/NXDN or D-Star destinations. Confirm that the particular upstream builds support bidirectional operation with your master and that the transcoder is compatible. A private DMR master is not bundled; use one administered by you that routes between the two peers. Do not bridge public networks without authorization. Do not run concurrent paired routes or duplicate return paths. Expect extra latency and possible voice degradation from tandem conversion.

Run `python3 -m kmd.bridge_plan P25-NXDN` (or DSTAR-P25 / DSTAR-NXDN) to print the service plan. After manual verification, `sudo python3 -m kmd.bridge_plan P25-NXDN --start --confirm-isolated` starts both services with rollback on immediate startup failure. This checks configuration existence and process status only; it cannot validate INI semantics, loops or audio. Stop both units printed by the planner using `sudo systemctl stop UNIT1 UNIT2`. The dashboard displays commands only. No automatic network changes or service enablement. Live end-to-end audio, upstream builds and hardware remain unverified. No direct converters or private master are included.

## v4.0 — Multi-network transmission (experimental)
The dashboard saves up to 12 ordinary talkgroup/reflector destinations. Adapter profile names are administrator-assigned. Saving does not connect or transmit. `python3 -m kmd.multicast --listen 19100 --ports 19101 19102 19103 --authorized` runs a localhost-only PCM fan-out after permission and isolation checks by the operator. Each configured adapter must bind its own listed UDP port, decode its network to signed little-endian mono 8 kHz 16-bit PCM (320 bytes/20 ms), send to 19100, and encode received PCM to its configured destination. It must suppress its own echoed audio and handle PTT/start/end, IDs and provider-specific prefix mapping. The first active source owns the floor until 800 ms of silence; other sources are dropped. No source echo is sent. This is not a complete gateway adapter, and the saved dashboard plan does not launch the router or provision adapters. DMR prefix settings remain in existing routing configuration. Live RF and interoperability are untested. Do not bridge public networks without permission.

## v4.1 managed live bridge (integration scaffold)
An administrator provisions `/etc/kmd-hotspot/voice-adapters.json` (root-owned, readable by kmd). Example schema below; executable names are placeholders, not shipped drivers. Each adapter must bind its assigned UDP port on 127.0.0.1, send 320-byte 20 ms signed little-endian 8 kHz mono PCM frames to listen only during received speech, and consume incoming frames to transmit with correct protocol framing/PTT. No echo of output frames. Each destination needs its own profile instance and port. The RF adapter must use an independent authorized audio interface or compatible modem/vocoder integration; do not open a modem already controlled by MMDVMHost.

```json
{"listen":19000,"rf":{"port":19001,"argv":["/usr/local/bin/your-rf-adapter","{port}","{listen}"]},"profiles":{"tgif":{"port":19002,"modes":["DMR"],"argv":["/usr/local/bin/your-dmr-adapter","{number}","{port}","{listen}"]}}}
```

After installing actual drivers and configuring registered credentials privately, save destinations, run `cd /opt/kmd-hotspot && sudo -u kmd .venv/bin/python -m kmd.livebridge --check`. With permission and isolated paths, `sudo systemctl start kmd-livebridge`; stop with `sudo systemctl stop kmd-livebridge`. Restart after changing destination list. The daemon starts configured adapter processes, distributes PCM, and stops the group on adapter exit; dashboard reports process state, not network login. No automatic start on install. Network-specific packet codecs/login drivers remain external.

RF acceptance checklist (not performed): use dummy load/shielded setup and independent calibrated receiver, verify board and firmware, RX/TX frequency and offset, duplex slots, BER and power, then verify one authorized destination at a time with a cooperating receiver, then multi-destination audio, reverse audio, collision handling, echo/loop suppression, loss of network and emergency stop. Record actual measurements before public use. Never use public talkgroups for uncontrolled testing.

## v4.2 - Audio Announcements (2026-11-17)
New left navigation tab with saved on/off controls, default off. Nationwide NWS active alerts are polled without geographic filtering. Tornado Warning and Severe Thunderstorm Warning activate their respective rooms; watches, tests and expired notices are excluded. Audio is locally synthesized from official NWS text, not original office audio. No EAS tones. Duplicate alert IDs are tracked on disk. Poll cycles are at least 60 seconds apart; lengthy speech can delay polling. Busy bridge audio can drop announcements; delivery is NOT verified. Never rely on this as a primary warning system.

For other NWR streams, administrator creates root-owned /etc/kmd-hotspot/weather-streams.json (readable by kmd), a JSON array of objects with id, name and verified HTTPS audio url. There is no universal official live stream directory; none are bundled. Enabled stream rooms play 15-second excerpts in rotation, not continuous simultaneous streams. Obtain redistribution permission and avoid feeds with alert tones. Add a unique unused weather_port (e.g. 19003) to the existing voice-adapters.json registry; restart livebridge after doing so. All rooms use the saved multi-network destinations and RF adapter; no per-room routing in this release. Actual network adapters remain external. Enable only after testing on isolated authorized routes. Install using existing installer (adds espeak and ffmpeg); start the configured livebridge then sudo systemctl start kmd-weather-audio. Stop with sudo systemctl stop kmd-weather-audio; toggles are independent. See service logs using journalctl -u kmd-weather-audio. NWS source: https://www.weather.gov/documentation/services-web-alerts and https://www.weather.gov/dsb/outages/report.php . No live API, RF or network delivery testing performed.

Verification: three offline alert selection checks and local PCM speech synthesis passed. Python, JavaScript and installer syntax checked. Full Flask suite blocked by missing Werkzeug dependency.

## v4.3 - All NWS offices: automatic warning audio (2026-11-17)
Enable All NWS offices - any warning in Audio Announcements and save the room toggles. The national active alert feed is not restricted by office, state or territory. Actual Alert and Update messages with event names ending in Warning are eligible; watches, advisories, tests and expired messages are excluded. Tornado and severe thunderstorm switches remain available independently. If selections overlap, a single alert ID is selected once per feed cycle (and recorded after local PCM submission). Updates with new IDs can be spoken again. All rooms default off on fresh installation; existing settings are preserved. The same saved multi-network destinations receive the PCM through the existing livebridge with authorized external adapters. No per-office original live audio is bundled; speech is synthesized. Local UDP submission is not confirmation of transmission. Busy routes, feed outages and serial announcement queues can delay or lose warnings. Not a substitute for official alerts. See v4.2 and v4.1 for setup.

Verification for v4.3: offline warning-selection unit test passed (multiple warning types, overlap, previously seen, test and disabled alerts); Python compilation and JavaScript syntax passed. Live NWS feed and RF delivery were not tested.

## v4.4 - User talkgroup and reflector announcements (2026-11-17)
In Audio Announcements, use User Talkgroup & Reflector Announcements. First save the desired destinations under Multi-network transmission and provision authorized working adapters as described in v4.1. Restart kmd-livebridge after installation or destination changes. Select the destination, type a message (up to 500 characters), choose Play now, Daily, Weekly or Every 10 minutes of inactivity, and select a time and day as applicable. For idle mode enter the group or reflector name as the spoken text. Queue/save; recurring rules can be turned off/on or removed. Manual requests expire after two minutes. Schedules use the Raspberry Pi local timezone and are attempted once per selected calendar day during the selected minute, only when the bridge has been quiet for two seconds. Busy or missed schedules are not replayed. Rules start only when explicitly added. Maximum 50 rules including manual entries; remove old ones. The attempted marker indicates local dispatch attempt, not delivery. Destination changes invalidate saved rules tied to the old target; recreate them.

Idle mode uses conservative bridge-wide quiet time, not independent remote talkgroup activity. It requires the target adapter registry profile to explicitly include `"rx_activity_verified":true` after the administrator verifies that the adapter reports all received speech, suppresses echo, and does not emit continuous silence frames. Ten minutes are measured from bridge startup or last received PCM or completed user announcement. Incoming PCM cancels pending synthesis or interrupts user audio; an in-progress message may be truncated and is not retried. Existing weather audio remains separate and receives priority if arriving during a user announcement. The adapter must support direct PCM injection to its configured target and release PTT on cessation. No RF adapter copy is sent for user announcements. No guarantee of remote channel silence or delivery. Never enable periodic announcements without network owner permission; follow identification and unattended operation rules. User controls require the authenticated administrator account and changed default password; no public talkgroup-user accounts are added.

Verification: three offline scheduling tests, Python compilation and JavaScript syntax passed. External protocol adapters, real network login, live audio delivery and physical RF testing remain unverified. Install/upgrade with existing installer after backing up settings; restart kmd-livebridge and dashboard service. Do not enable unattended announcements before isolated acceptance testing.

## v4.5 - Classic navy local dashboard
Restores the navy background, bright blue gradient headers, cyan borders, color-coded status and left navigation shortcuts for all configuration panels. Login, monitor and audio announcements share the theme. Shortcuts scroll to existing controls; they do not create separate backend pages. Install using existing installer or deploy the updated templates and static files to the installed application and restart its dashboard service; refresh browser cache. No protocol or RF changes; external adapters and live testing remain outstanding.

## v4.6 - Reference-style navy console (2026-11-17)
Recreates the supplied v2.3 reference palette with compact navy cards, electric-blue header gradients, cyan outlines, white form fields and status colors. The landing dashboard shows saved settings and locally observed traffic, with dedicated navigation views for all 14 existing configuration sections, Monitor and Audio Announcements. No simulated live values are used; unavailable CPU/memory/temperature are labeled as such. Existing services and controls remain; no new reboot, backup or update controls are implied. Deploy using the existing installer after backing up settings. External adapters and live RF verification remain outstanding.

## v4.7 - Modern classic navy interface
Modernized the v2.3 reference palette and quick actions across dedicated configuration views.

## v4.8 - Optional server authentication
Digital Networks: each DMR profile has optional password and API key fields, saved independently. Reflectors / Gateways: select REF, XRF, DCS, XLX, YSF, FCS, P25, NXDN, DAPNET or FM to save a separate credential pair for that configured gateway family. Blank inputs retain existing secrets; select Clear to remove them. Saved values never appear in dashboard responses; only presence flags appear. Change the initial dashboard password first. Credentials are stored in the existing owner-only settings JSON (mode 0600), not encrypted at rest. Use HTTPS or a trusted isolated LAN; do not share backups. Existing DMR password is passed to DMRGateway on Apply. API keys and new gateway-family passwords are stored only; protocol-specific consumption requires adapter integration. Existing DAPNET transmitter key remains separate. One credential pair per non-DMR family, not per individual remote reflector. No live authentication or RF testing. Python compilation and JavaScript syntax checked; Flask tests unavailable because dependencies are absent.

## v4.9 - Local server API key generation (2026-11-17)
Digital Networks and Reflectors / Gateways now include Generate API key buttons. The authenticated, CSRF-protected dashboard endpoint creates a fresh 256-bit random URL-safe credential using Python secrets, only after the initial password has been changed. The generated value fills the masked form field; Save explicitly stores it using the existing credential settings (owner-only permissions, not encrypted). A response is marked no-store. To copy a generated key select the field and copy it before saving; saved keys are not returned. Generating does not revoke or register an external API key. Only use generated values with servers that you administer and configure to accept them. For third-party servers use provider-issued keys. No new inbound API authentication or protocol adapter is included. Existing credentials remain unchanged until Save. Live server and RF operation not verified; Flask dependency unavailable in this environment.

## v5.0 - Neon Blue Edition (2026-11-17)
Replaces the navy console palette with luminous electric blue backgrounds, cyan outlines, brighter gradients, and high-contrast white text on all local dashboard views and login. Existing layout, credential controls, status semantics and backend behavior are unchanged. Use the existing installation procedure and refresh browser cache. Physical RF and live network operation remain unverified.

## v5.1 - Light Gray / Neon Blue Edition (2026-11-17)
Shared CSS changes all local views and login to light gray surfaces, neon blue title bars and black text. Status colors are retained as fills and indicators, not colored text. Existing controls and backend logic are unchanged. Deploy using the existing installation procedure after backing up settings and refresh the browser cache. Offline screenshots use default configuration; live RF and network authentication remain unverified.

## v5.2 - Smoke Gray / Neon Blue Edition (2026-11-17)
Changes the shared interface background to medium smoke gray (#B9BEC3), panels to #CDD1D5 and navigation to #AEB4BA. Neon blue title bars, black text and colored status indicators remain. Applies to login, dashboard and all tabs. CSS-only change; existing backend and configuration are unchanged. Back up settings before deployment and refresh the browser cache. Offline previews are not live hardware verification.

## v5.3 - Dark Smoke Gray / Neon Blue Edition (2026-11-17)
Darker neutral gray background (#858585), navigation (#969696), panels (#A0A0A0) and table surfaces (#B8B8B8). Neon blue section titles and black labels remain, with existing colored status indicators. Shared CSS applies to all views and login. No backend changes. Back up settings before using the existing installer; refresh browser cache. Offline previews do not verify live RF or network operation.

## v5.4 - Wired Ethernet (2026-11-17)
Connect CAT5/CAT5e/CAT6 RJ45 to the Pi Ethernet port (or a Linux-compatible USB Ethernet adapter) and a DHCP-enabled router. Raspberry Pi OS / NetworkManager handles automatic link and IP setup. Under Wi-Fi / Network, the dashboard reports detected hardware interfaces, carrier, negotiated speed, IP addresses and default routes every 15 seconds. The optional command `sudo bash scripts/ethernet-prefer.sh eth0` (substitute actual interface) sets an existing DHCP profile to autoconnect with route metric 50; reconnect locally or reboot to apply. Ensure Wi-Fi has a higher route metric for wired-first routing. Existing Wi-Fi profiles are retained. Automatic failover depends on OS route settings, Wi-Fi availability and link state; no internet health probe or seamless radio session migration is implemented. Static IP is managed in Raspberry Pi OS, not this dashboard. Open http://pi-star.local/ or the assigned IP from the same LAN. Two offline unit tests, Python compilation, JavaScript syntax and shell syntax passed; physical Ethernet, failover and RF transmission not tested. Back up settings before upgrade.

## v5.5 - Raspberry Pi backward compatibility

Target: Raspberry Pi 1 A/B/A+/B+, Zero/Zero W/WH, Pi 2, 3, Zero 2 W, 4, 400, 5 and compatible Compute Modules; use a maintained OS image appropriate to the board, 32-bit on ARMv6 and other 32-bit-only hosts. Python 3.9+ is required, and repositories must supply working dependencies. Native gateway builds remain external and are not validated on ARM here. No universal support or real-time performance guarantee.

- Dashboard reports detected host model, architecture and RAM; the installer selects two Waitress threads on legacy or low-memory hardware (otherwise the default). Builds use one compiler job already. Optional bridges, audio and weather workloads may overwhelm older hardware; enable only what is needed.
- Discovery accepts UART aliases /dev/serial0 and /dev/serial1, USB tty devices, and persistent /dev/serial/by-id paths; duplicate aliases are grouped. The configuration validator accepts persistent by-id paths. No automatic port replacement or firmware flashing. Review UART enablement, serial console conflicts, Bluetooth routing and modem permissions on the target OS; Pi 5 GPIO UART routing differs from older models.
- MMDVM_HS simplex/duplex hats, JumboSpot, ZUMspot, DVMEGA and USB MMDVM are compatibility targets, not certified devices. Actual supported modes depend on modem protocol and firmware. No proprietary firmware or standalone network hotspot support is implied.
- Future release gate: run offline regressions, then test boot, login, UART/USB, simplex/duplex RF, each supported modem mode, Ethernet (if available), Wi-Fi/failover (if available), reconnect and sustained load on each representative board. Preserve working configs and never force upgrades or firmware changes. Mark untested hardware explicitly. Use a spare SD card for migration from stock Pi-Star/WPSD; do not install alongside an active controller.
- Offline test limitations: full pytest collection blocked by missing Werkzeug in this environment; no physical ARM hardware or RF testing. See release response for test outcome.

## v5.6 — Email password recovery
Login > Reset Password > enter registered email > Send recovery email. Open the emailed HTTPS address, enter the one-time code and choose a new password. Codes expire after 15 minutes, are single-use and are lost if the service restarts. Existing sessions become invalid after password change. Original passwords remain hashed and cannot be emailed.

Administrator setup (disabled by default): configure HTTPS on the reverse proxy first (trusted certificate, no direct untrusted HTTP access), set KMD_HTTPS=1 for the dashboard service, and use `sudo systemctl edit kmd-dashboard` with `[Service]` and `EnvironmentFile=/etc/kmd-hotspot/recovery.env`. Create that root-owned 0600 file containing the following values (replace examples):

```
KMD_HTTPS=1
KMD_RECOVERY_EMAIL=owner@example.com
KMD_RECOVERY_URL=https://pi-star.example.com
KMD_SMTP_HOST=smtp.example.com
KMD_SMTP_PORT=587
KMD_SMTP_USER=owner@example.com
KMD_SMTP_PASSWORD=provider-app-password
KMD_SMTP_FROM=owner@example.com
```

Use port 587 STARTTLS or 465 TLS; provider credentials may require an app password. Run `sudo systemctl daemon-reload` then `sudo systemctl restart kmd-dashboard`. Test a recovery email before relying on it. The example values are not working credentials. The default HTTP installer does not provision HTTPS. Recovery requires internet and working mail delivery; the reset address must be reachable from the owner's browser. A global 60-second request throttle applies. No new dependencies; physical boards and live SMTP not tested.

## v5.8 — Global Live
Opt-in directory and keyboard text messaging. Global Live is a browser-driven presence client (30-second polling, 90-second expiry); leaving the browser stops heartbeats. The mode is manually selected from configured modes, not detected live. The relay is not hosted by this package. Provision a shared HTTPS relay on a separate server with Flask and waitress. Set `KMD_GLOBAL_REGISTRY` to an owner-only JSON file containing a list of objects with `call`, `name`, `country` (uppercase ISO two-letter), and unique random `token` (generate using `python -c 'import secrets; print(secrets.token_urlsafe(32))'`). Verify operator identity manually before issuing credentials. Set `KMD_GLOBAL_DB` to a private writable SQLite path. Run `waitress-serve --listen=127.0.0.1:8090 --call kmd.global_live:relay_from_env` behind a correctly configured HTTPS reverse proxy. Configure rate limits at that proxy. On each Pi, set `KMD_GLOBAL_URL` and `KMD_GLOBAL_TOKEN` in a protected service environment file for the dashboard service and restart it. Do not expose the Pi dashboard publicly. Open Global Live, select mode, click Go online, select a station or enter its callsign and type a message. Go offline removes presence; loss of connection expires it after 90 seconds. Messages are retained for up to seven days (cleanup on relay requests), readable by relay administrators, not end-to-end encrypted; no RF delivery or radio SMS decoder is implemented. A registered token is not proof of unmodified KMD software. Radio adapter implementation and physical tests remain outstanding. No new Pi dependencies. Directory currently limited to 500 stations and latest 100 messages per operator.


## v5.9 — boot and color display update
- SD image builder now injects a systemd first-boot installation service into the root partition. Flash the generated `.img`, not the ZIP. First boot requires working network and package repositories; installation is **not** preinstalled or verified on real Pi hardware.
- Display selection: None, limited auto-detect, SSD1306, SH1106, ST7735, ST7789. Auto-detect only checks I²C address 0x3c and may mistake a different controller; SPI cannot be identified reliably. Select manually when necessary.
- Color flag assets for US, GB, CA, DE, FR and AU render when the active station record supplies an ISO alpha-2 country code; other countries show text until additional flag assets are installed. No callsign-based geolocation.
- Existing rotation, version, mode and active callsign remain. All hardware features need testing on each screen/modem combination.


## v6.0 preinstalled image builder

Use `sudo bash scripts/build-preinstalled-sd-image.sh BASE_PI_OS.img KMD-READY.img` on a Linux host with a compatible Raspberry Pi OS image, working build-time internet, enough free space in the image root partition, and ARM native execution or correctly configured QEMU/binfmt. The builder installs OS packages, Python virtual environment, KMD services and nginx **during image construction**, so first boot does not need to download KMD packages. Flash `KMD-READY.img` using Raspberry Pi Imager or Balena Etcher. A completed image was **not** produced with this release because no compatible base OS image or ARM execution environment was supplied. Radio firmware and MMDVM gateways are not preinstalled by this builder; hardware setup, radio configuration and first-boot validation remain required. The installer stops on errors instead of shipping a misleading ready image. Do not use on an existing configured Pi-Star image.


## v6.0.1 image build reliability patch

- Both image-builder entry points now use the preinstallation workflow. The former first-boot installer image builder is no longer the default.
- Checks minimum available root filesystem space before provisioning and verifies installed service and application files.
- Preserves the target image DNS configuration during chroot provisioning.
- The output is a Raspberry Pi OS image containing KMD application dependencies; a Linux host, suitable ARM Raspberry Pi OS image and internet access **during the build** are still required. First boot does not need internet to install the dashboard.
- The **radio stack is not preinstalled by this workflow**. Modem firmware, RF drivers, optional display drivers and gateway binaries need additional integration and physical hardware validation before claiming a ready-to-use radio hotspot.
- A downloadable prebuilt .img is **not included** because no base Raspberry Pi OS image or Pi hardware validation is available in this build environment.
- Older boards need a matching 32-bit OS, appropriate architecture and adequate free space; no universal compatibility certification is claimed.


## v6.0.4 - local access and image-builder corrections
- Local hostname changed to `kmdhotspot`, intended browser address `http://kmdhotspot.local/` on networks supporting mDNS; fallback: IP address assigned by DHCP.
- Updated the optional screen's displayed software version to v6.0.4.
- Failed image builds now delete their incomplete output instead of leaving a misleading flashable-looking `.img`.
- balenaEtcher is supported as the flashing application for a successfully produced raw `.img`.
- Ethernet DHCP uses the underlying Raspberry Pi OS networking; Wi-Fi provisioning still depends on base image configuration.
- **Not a ready-to-flash image:** this archive contains source and an image builder. No actual ARM image build, physical boot, display or RF tests were performed.
- First login still uses the legacy `pi-star` account and initial password `raspberry` with mandatory password change; do not expose port 80 to the internet. A secure unique first-boot credential flow remains outstanding.
- Older Pi and newer Pi image targets must be built and physically validated separately.

## Automatic hardware inventory (compatibility update)
`python -m kmd.hardware_detect` now inventories the Raspberry Pi model and
available UART, SPI, and I2C interfaces. This is safe, read-only discovery.
It **does not** identify every MMDVM board, determine a SPI screen controller,
or automatically select/flash firmware. A connected modem or display must be
confirmed in the configuration UI before RF operation. The Linux kernel and
bootloader must support the board **before** this Python detector can run.
Therefore automatic detection cannot turn one incompatible OS image into a
universally bootable image. Separate image families may still be necessary.
No hardware boot/RF test has been completed for this change.

## v6.0.4 changes
Read-only Raspberry Pi model and interface inventory module and two automated tests. Universal boot, modem autodetection, and display identification remain unverified and are not claimed.

## Open-source license

Original KMD code is licensed under the MIT License (see LICENSE). Bundled third-party software retains its own license terms. No paid software license or activation is required. Official repository write access remains controlled by its maintainers.

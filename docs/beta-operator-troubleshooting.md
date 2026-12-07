# Beta operator walkthrough and troubleshooting

## Install and connect
Back up your existing card. Choose the 32-bit or 64-bit image appropriate to your Pi; older boards are not universally verified. Check the matching SHA256SUMS file. Flash the img.xz in Balena Etcher and wait for validation. If validation fails, verify the download, try a known-good card and reader, and retain the error. Do not assume a successful flash proves boot or RF operation. Connect Ethernet to a DHCP router first. Find the Pi IP in the router if pi-star.local does not resolve. Wi-Fi configuration may require the documented local terminal scripts; fallback AP behavior is not hardware validated.

## Dashboard and security
Sign in on a trusted LAN with the initial pi-star account and change the initial password to at least 12 characters before applying RF settings. Never port-forward the dashboard. Refresh status updates the displayed service information; Log out ends the session. Recovery requires administrator-configured email and HTTPS.

## Appearance
Open Appearance, select a preset or choose page background, panel, accent and text colors. Preview changes before Save colors. Contrast validation may disable saving; choose more contrasting colors. Restore original returns to the original palette when saved. Cancel or Escape restores the saved palette. Preferences are browser-local and do not change RF settings.

## Hardware and radio
Confirm detected serial port and exact modem firmware; discovery does not prove compatibility. Enter your licensed callsign, registered ID, authorized RX/TX frequencies, color code, NAC and RAN appropriate to your modes. Select simplex or duplex only as supported by hardware. Save radio settings, then Apply. Calibration requires controlled test equipment and authorized operation; cancel restores the baseline. BER is measured, not guaranteed zero. TX auto measurement needs an independent adapter. Do not use beta equipment for emergency communications.

## Networks and routing
Save a unique profile ID, provider network, actual master hostname and UDP port. Enter provider-issued credentials; generated keys must be registered remotely. Blank credential fields retain saved values unless Clear is selected. Enable the profile and add a routing rule with the correct slot and regular talkgroup; automatic prefixes use the saved profile. Avoid duplicate RF routes. Apply and inspect service logs. Reflector destinations require valid installed host directories and supported gateways. D-Star, DAPNET and external bridges need separate provisioning. Multi-network destinations are a plan, not proof of live audio fanout. Paired bridges and cross-mode engines are experimental.

## Monitor and display
Use talkgroup, mode, country and connection filters to narrow local activity; sort options reorder rows. Refresh now or enable five-second refresh. Full screen expands the view. Missing metadata is unknown; signal is local RSSI, not remote signal strength. Possible Double is not proof of collision. Select a supported display driver and rotation, enable only after verifying wiring and save. Disable the display if unsupported.

## Audio and Global Live
Weather toggles select warning rooms; save selections. Announcements require an authorized active destination, message and schedule; weekly uses the selected day, idle requires verified activity. These are supplemental and delivery is not guaranteed. DTMF requires demodulated analog audio and configured codes. Analog gain, external vocoder and transport selections do not establish digital transcoding. Key-up WAV settings require an authorized compatible recording and external PTT integration. Global Live needs a configured relay; select mode, go online or offline, filter stations and address messages by callsign. Radio SMS is not connected.

## Diagnostics and bug reporting
The collector is opt-in through the administrator-managed /etc/kmd-hotspot/diagnostics-opt-in marker. Without consent it removes its queue. The timer runs after three minutes and then five minutes after service completion. It records allowlisted failed service, result, architecture, version and timestamp; no raw logs or credentials. Reports are deduplicated, retained up to seven days and sent in batches of five to the HTTPS URL in /etc/kmd-hotspot/diagnostics-endpoint, if configured. The receiver and automatic GitHub issue creation are not implemented. Do not claim automatic delivery. Review local service status and logs; redact secrets before manually reporting a bug at https://github.com/ke4kmd/KMD-HOTSPOT/issues. Include version, Pi model, modem, reproduction steps, expected and actual results, and sanitized errors.

## Troubleshooting
No boot: verify card, power supply, architecture and image checksum. No dashboard: check DHCP address, LAN isolation and nginx/dashboard status. No RF: verify modem port, firmware, frequencies and mode, then inspect MMDVMHost logs. No network: check DNS, provider host/port, credentials, route and provider authorization. High BER: use controlled calibration, never force a zero reading. No audio: verify adapters, ALSA device and service logs; experimental integrations may not be available. No bug upload: verify consent, endpoint configuration and internet connectivity; central receiver is still pending. Back up settings securely before replacing an image.

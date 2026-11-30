# v6.0.5 voice integration and latency policy

KMD does **not** bundle AMBE, AMBE+2, IMBE, or hardware-vocoder firmware.
Optional helpers must be installed and lawfully licensed by the operator.
Default state is original, untouched digital audio.

## Local PCM enhancement
The `kmd.livebridge` service accepts 320-byte 20-ms signed-16-bit
little-endian 8-kHz mono PCM datagrams from configured local adapter
processes. Its optional `voice-adapters.json` field
`"pcm_enhancement": {"profile": "professional"}` applies ADAE to
local PCM only. Existing gateway adapters must actually supply PCM;
the MMDVM-Host digital RF gateway is **not** directly connected here.
Enhancement is bypassed if computation exceeds 8 ms per datagram.
The status JSON includes enhanced and bypass counters.
The service remains opt-in via existing authorized bridge configuration.

## Codec backend contract
`kmd.vocoder_backend.PersistentCodec` uses one long-lived Unix-domain
connection per stream, rather than invoking a process on every voice
frame. No helper daemon is shipped. A compatible external program must
listen on an administrator-provisioned Unix socket and implement:
request = `KMD1` + D/E operation + A/B/I codec selector +
little-endian 16-bit payload size + bytes;
response = `KMD1` + one-byte status (0 = success) +
little-endian 16-bit payload size + bytes.
Decoded PCM is 16-bit little-endian mono. A helper owns device access,
codec framing and any licensed AMBE/IMBE implementation. Configure
per-device backend only in trusted local settings. The helper should
run in a separate unprivileged service with tight device permissions.

`VoicePipeline` accepts eligible unencrypted extracted voice payloads
only. It rejects wrong lengths, returns original frames for missing or
failing codecs, and disables enhancement after timeouts or deadline
misses. It cannot distinguish RTP/DMR headers by itself; the protocol
adapter must extract and verify voice payloads. **Do not feed raw
MMDVM protocol packets to the codec.**

## Still required for real digital voice enhancement
- Licensed backend/helper plus actual codec device driver or software
- Network/RF-specific frame parser and encoder integrated into a
  bidirectional real-time gateway that preserves identifiers and timing
- End-to-end latency measurements with 32-bit and 64-bit Raspberry Pis
- Tests for RF framing, codec bit rates, corrupt data, timeouts,
  overload, reconnect, hardware absence and codec licensing

## Limitations
20-ms audio frames do not grant unlimited buffering time; two codec
operations and DSP share the caller's latency budget. Python socket
scheduling can still block, and the bounded deadline is checked after
completion, so this code is **not yet validated for live RF routing**.
Raw digital voice remains untouched when the optional path is absent.

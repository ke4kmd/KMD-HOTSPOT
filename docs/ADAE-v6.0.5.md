# KMD ADAE experimental development
Default: original RF audio, no changes to MMDVMHost or gateways.
PCM prototype only; no AMBE/IMBE codec or live integration included.
Required before enabling: licensed codec integration, protocol timing and signaling preservation, per-stream state, latency/CPU benchmarks, fail-open routing and hardware tests.
Planned controls: independent RX/TX, per-network profiles, per-radio gain, meters, clipping, A/B comparison, optional external vocoder, consent-based error reporting, unsupported-mode bypass.
Noise suppression, de-essing and dashboard controls are not implemented.
Never process encrypted or unsupported frames; preserve original frame routing.

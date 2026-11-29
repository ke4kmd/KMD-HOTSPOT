# Audio diagnostics v6.0.5
The collector monitors loaded audio/vocoder and ALSA services for failed state. Future KMD audio service names are reserved; they are not currently installed.
Manual reports cover original and enhanced audio.
Future live integration must emit bounded structured events for codec initialization, encode/decode failure, missing hardware, clipping, silence during active voice, frame loss, buffer underrun/overrun, latency, overload, unsupported mode and bypass failure. Include only allowlisted mode, direction, profile, error code and aggregate numeric counters. No PCM, encoded voice, callsigns, DMR IDs, raw logs or credentials. Require consent, deduplication and rate limits. Subjective sound quality requires manual reports; metrics cannot establish perceived quality.
Live event producers, dashboard, receiver and end-to-end tests remain pending.

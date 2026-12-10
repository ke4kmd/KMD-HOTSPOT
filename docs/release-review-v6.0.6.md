# v6.0.6 public beta build and review

Release configuration records owner authorization. PR run 44 passed the Python 3.9 and 3.12 checks and browser appearance checks. That run skipped SD generation and publication. The checks below apply to the subsequent release build.

The builder checks a separately pinned Raspberry Pi OS download and SHA-256 digest for each architecture. It records installed package revisions, exports notices and RF sources, and resolves each installed OS source version against the configured distribution indexes. The source job downloads archives and checks their sizes and SHA-256 digests. A missing exact source blocks publication. Review firmware terms and the package notices for the built images when assessing redistribution.

The finished image has no build-time dashboard key, SSH host keys or random seed. The dashboard service creates a per-device session key on startup. The first login requires a password change before dashboard use. The diagnostics service sends reports only when opted in and configured with an HTTPS endpoint.

For each architecture, the build validates the partition table, both filesystems, compressed image, expanded size, checksum and a simulated write/readback. These checks do not exercise a physical SD card, Pi or modem. The public release job compares its downloaded draft assets against its verified local inputs before publishing the prerelease.

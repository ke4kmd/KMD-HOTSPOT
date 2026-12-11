# Third-party licensing

The MIT license applies to original KMD materials for which the rights holder can grant permission. Raspberry Pi OS, Python dependencies, MMDVMHost and radio gateways retain their respective licenses. Nothing in KMD's license restricts rights under those licenses.

The SD image contains package and RF revision inventories in /usr/share/kmd-release-inventory. Installed package notices and upstream source trees are retained by the image build where available.

For release builds, KMD-source-index.zip contains the package inventories, installed notices, RF source archives with their build recipe, and an index of exact OS and Python source files for each image. Each digest directory in the numbered source ZIPs contains an upstream source file. Use SHA256SUMS-source.txt to verify the source ZIPs. KMD build and installation scripts are in the tagged repository. Upstream packages and firmware retain their own notices and hardware-specific terms.

## Gateway directories

The snapshot in static/directories includes the Pi-Star public host lists for D-Plus, DExtra, DCS, P25, NXDN and YSF. Original headers identify upstream contributors, including DVRef. The FCS room directory comes from g4klx/YSFClients. These directories provide addressing data for the KMD dashboard and installed gateways.

"""Install the bundled directory snapshot in each gateway's native format."""
import json
import shutil
import sys
from pathlib import Path

source = Path(__file__).resolve().parents[1] / "static/directories"
destination = Path(sys.argv[1])
for mode in ("P25", "NXDN"):
    shutil.copyfile(source / (mode + "_Hosts.txt"), destination / (mode + "Hosts.txt"))
for family in ("DPlus", "DExtra", "DCS"):
    filename = family + "_Hosts.txt"
    shutil.copyfile(source / filename, destination / "dstar-hosts" / filename)
shutil.copyfile(source / "FCSRooms.txt", destination / "FCSRooms.txt")
rows = []
for line in (source / "YSF_Hosts.txt").read_text().splitlines():
    if not line or line.startswith("#"):
        continue
    identifier, label, description, address, port, count, *_ = line.split(";")
    country, separator, name = label.partition("-")
    if not separator:
        country, name = "XX", label
    rows.append(dict(designator=identifier, country=country, name=name,
                     use_xx_prefix=country=="XX", user_count=count, description=description,
                     ipv4=address, ipv6=None, port=int(port)))
(destination / "YSFHosts.json").write_text(json.dumps({"reflectors":rows}))

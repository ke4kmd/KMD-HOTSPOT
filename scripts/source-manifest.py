"""Resolve the installed OS packages against signed APT source indexes."""
import json
import subprocess
import sys
from email.parser import Parser
from pathlib import Path
from urllib.parse import urljoin


def paragraphs(lines):
    section = []
    for line in lines:
        if line.strip():
            section.append(line)
        elif section:
            yield Parser().parsestr("".join(section))
            section = []
    if section:
        yield Parser().parsestr("".join(section))


def main(root):
    required = set()
    for line in (root / "os-source-packages.tsv").read_text().splitlines():
        _, _, _, name, version = line.split("\t")
        required.add((name, version))
    indexes = subprocess.check_output(["apt-get", "indextargets", "Identifier: Sources"], text=True)
    packages = {}
    for index in paragraphs(indexes.splitlines(True)):
        with subprocess.Popen(["/usr/lib/apt/apt-helper", "cat-file", index["Filename"]],
                              stdout=subprocess.PIPE, text=True, errors="replace") as reader:
            for record in paragraphs(reader.stdout):
                key = (record["Package"], record["Version"])
                if key not in required or key in packages:
                    continue
                files = []
                for row in record["Checksums-Sha256"].splitlines():
                    if row.strip():
                        digest, size, name = row.split()
                        url = urljoin(index["Repo-URI"].rstrip("/") + "/", record["Directory"] + "/" + name)
                        files.append(dict(url=url, name=name, size=int(size), sha256=digest))
                if not any(item["name"].endswith(".dsc") for item in files):
                    raise ValueError(f"Missing source descriptor for {key}")
                packages[key] = files
            if reader.wait():
                raise RuntimeError(f"Cannot read {index['Filename']}")
    # Raspbian can omit the unchanged Debian dbus source from its own index.
    dbus = ("dbus", "1.16.2-2")
    if dbus in required and dbus not in packages:
        pinned = Path(__file__).with_name("dbus-1.16.2-2-source.json")
        packages[dbus] = json.loads(pinned.read_text())
    missing = sorted(required - packages.keys())
    if missing:
        raise SystemExit(f"Missing exact OS source versions: {missing}")
    data = [dict(package=k[0], version=k[1], files=v) for k, v in sorted(packages.items())]
    (root / "os-source-downloads.json").write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

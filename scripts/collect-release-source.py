"""Prepare downloadable source volumes for the two finished images."""
import hashlib
import json
import re
import subprocess
import tempfile
from contextlib import ExitStack
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_STORED


def download(item, path):
    parts = urlsplit(item["url"])
    if parts.scheme not in ("http", "https"):
        raise ValueError("Unexpected source protocol")
    urls = [parts._replace(scheme="https").geturl()]
    if parts.hostname == "raspbian.raspberrypi.com" and parts.path.startswith("/raspbian/pool/"):
        pool_path = parts.path.removeprefix("/raspbian")
        urls = [base + pool_path for base in (
            "https://archive.raspbian.org/raspbian",
            "https://mirror.fcix.net/raspbian/raspbian",
            "https://deb.debian.org/debian",
        )] + urls
    for url in urls:
        result = subprocess.run([
            "curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
            "--connect-timeout", "10", "--speed-limit", "1024", "--speed-time", "60",
            "--proto", "=https", "--proto-redir", "=https", "--output", str(path), url,
        ])
        if result.returncode or path.stat().st_size != item["size"]:
            continue
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() == item["sha256"]:
                return
    raise ValueError(f"No verified download for {item['name']} from {urls}")


def main():
    root = Path("source-assets")
    root.mkdir()
    sources = {}
    inventory = {}
    for bits in ("32", "64"):
        review = Path("retained/review") / bits
        packages = json.loads((review / "os-source-downloads.json").read_text())
        python = []
        for line in (review / "python-packages.txt").read_text().splitlines():
            name, version = line.split("==")
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", name + version):
                raise ValueError(f"Unsupported Python requirement {line}")
            with urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60) as response:
                release = json.load(response)
            dist, = [item for item in release["urls"] if item["packagetype"] == "sdist"]
            python.append(dict(package=name, version=version, files=[dict(
                url=dist["url"], name=dist["filename"], size=dist["size"], sha256=dist["digests"]["sha256"])]))
        inventory[bits] = {"os": packages, "python": python}
        for package in packages + python:
            for item in package["files"]:
                sources.setdefault((item["sha256"], item["name"]), item)

    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        volume = None
        number = 0
        used = 0
        for (digest, name), item in sorted(sources.items()):
            if not re.fullmatch("[0-9a-f]{64}", digest) or Path(name).name != name:
                raise ValueError(f"Invalid source entry {name}")
            size = item["size"]
            if not 0 < size <= 2_000_000_000:
                raise ValueError(f"Invalid source size for {name}")
            path = Path(temp) / "download"
            download(item, path)
            if volume is None or used + size > 2_000_000_000:
                stack.close()
                number += 1
                volume = stack.enter_context(ZipFile(root / f"KMD-source-{number:03}.zip", "x", ZIP_STORED))
                used = 0
            volume.write(path, f"{digest}/{name}")
            used += size
    with ZipFile(root / "KMD-source-index.zip", "x") as index:
        index.writestr("packages.json", json.dumps(inventory, indent=2))
        for path in sorted(Path("retained/review").rglob("*")):
            if path.is_file():
                index.write(path, path.relative_to("retained"))
    with (root / "SHA256SUMS-source.txt").open("w") as checksums:
        for path in sorted(root.glob("*.zip")):
            with path.open("rb") as f:
                print(hashlib.file_digest(f, "sha256").hexdigest(), path.name, sep="  ", file=checksums)


if __name__ == "__main__":
    main()

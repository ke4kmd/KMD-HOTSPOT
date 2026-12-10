#!/usr/bin/env python3
"""Verify collected distribution evidence; not a legal approval."""
import pathlib, sys, tarfile
for bits in ("32", "64"):
    root = pathlib.Path("review") / bits
    packages = [line.split("\t")[0] for line in (root / "os-packages.tsv").read_text().splitlines() if line.strip()]
    missing = [p for p in packages if not (root / "os-notices" / (p + ".txt")).is_file()]
    if missing:
        raise SystemExit(f"{bits}: missing copyright notices: {missing}")
    for line in (root / "radio-revisions.tsv").read_text().splitlines():
        name, revision = line.split("\t")
        archive = root / "radio-source" / f"{name}-{revision}.tar.gz"
        with tarfile.open(archive, "r:gz") as source:
            if not any(pathlib.PurePosixPath(n).name.lower() == "makefile" for n in source.getnames()):
                raise SystemExit(f"Missing build script: {archive}")
    if not any((root / "python-notices").rglob("METADATA")):
        raise SystemExit(f"{bits}: missing Python metadata")
    print(f"{bits}: collected copyright and RF source evidence verified")
print("Evidence verification is not corresponding-source or legal approval.")

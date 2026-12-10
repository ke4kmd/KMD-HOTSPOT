"""Conservative credential pattern scan; not a complete secret audit."""
import re
import subprocess
import sys

patterns = {
    "GitHub token": rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})",
    "AWS access key": rb"(?:AKIA|ASIA)[A-Z0-9]{16}",
    "Private key": rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----",
}
objects = subprocess.check_output(["git", "rev-list", "--objects", "--all", "HEAD"]).splitlines()
findings = 0
for entry in objects:
    oid = entry.split(b" ", 1)[0].decode("ascii")
    kind = subprocess.check_output(["git", "cat-file", "-t", oid]).strip()
    if kind != b"blob":
        continue
    data = subprocess.check_output(["git", "cat-file", "blob", oid])
    for label, pattern in patterns.items():
        if re.search(pattern, data):
            print(f"Review required: {label}; object {oid}")
            findings += 1
print(f"Credential pattern findings: {findings}")
sys.exit(bool(findings))

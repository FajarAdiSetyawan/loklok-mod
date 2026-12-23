#!/usr/bin/env python3
"""Package verified APKs, manifest, and testing instructions into a local ZIP."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"
REPORTS = ROOT / "reports"
DEST = ROOT / "compatibility-test-phase5-artifacts.zip"


def add_file(zf: zipfile.ZipFile, path: Path, arcname: str) -> None:
    if not path.exists():
        raise SystemExit(f"required file missing: {path}")
    if re.search(r"(keystore|signing|\.jks|\.p12|password|secret)", arcname, re.IGNORECASE):
        raise SystemExit(f"refusing to package sensitive-looking path: {arcname}")
    zf.write(path, arcname)


def main() -> int:
    required_artifacts = [
        "arm64-v8a/baseline.apk",
        "arm64-v8a/mmkv-1.2.5.apk",
        "arm64-v8a/mmkv-latest.apk",
        "arm64-v8a/native-logging.apk",
        "x86_64/mmkv-1.2.5.apk",
        "x86_64/mmkv-latest.apk",
        "x86_64/native-logging.apk",
        "build-manifest.json",
        "SHA256SUMS.txt",
    ]
    with zipfile.ZipFile(DEST, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in required_artifacts:
            add_file(zf, ARTIFACTS / rel, f"artifacts/{rel}")
        add_file(zf, ROOT / "README.md", "README.md")
        add_file(zf, ROOT / "TESTING.md", "TESTING.md")
        add_file(zf, ARTIFACTS / "README.md", "artifacts/README.md")
        if (REPORTS / "build-verification.md").exists():
            add_file(zf, REPORTS / "build-verification.md", "reports/build-verification.md")

    with zipfile.ZipFile(DEST) as zf:
        names = zf.namelist()
    digest = hashlib.sha256(DEST.read_bytes()).hexdigest()
    package_manifest = {
        "zip": DEST.name,
        "sizeBytes": DEST.stat().st_size,
        "sha256": digest,
        "entries": names,
    }
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "package-manifest.json").write_text(json.dumps(package_manifest, indent=2) + "\n", encoding="utf-8")
    print(f"ZIP: {DEST}")
    print(f"Size: {DEST.stat().st_size} bytes")
    print(f"SHA-256: {digest}")
    for name in names:
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

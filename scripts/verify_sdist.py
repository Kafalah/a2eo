# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXPECTED_VERSION = "0.4.3a0"


def main() -> int:
    archives = sorted(DIST.glob(f"a2eo-{EXPECTED_VERSION}.tar.gz"))
    if len(archives) != 1:
        raise SystemExit(f"expected exactly one a2eo-{EXPECTED_VERSION}.tar.gz, got {[p.name for p in archives]}")
    archive = archives[0]
    prefix = f"a2eo-{EXPECTED_VERSION}/"
    required = {
        "pyproject.toml",
        "README.md",
        "HANDBOOK.md",
        "LICENSE",
        "NOTICE",
        "COPYRIGHT",
        "RELEASE_NOTES_v0.4.3-alpha.md",
        "reports/v0.4.3-alpha-publication-closure-final-verification-zh-en.md",
        "docs/introduction.zh-CN.md",
        "docs/introduction.en.md",
        "docs/manuals/01-quickstart-zh-en.md",
        "spec/profile-v0.4.0-alpha.md",
        "conformance/manifest-v0.4.3-alpha.json",
        "schemas/connector-contract.schema.json",
        "scripts/check_release_consistency.py",
        "tests/test_release_consistency_v043.py",
        "src/a2eo/__init__.py",
    }
    with tarfile.open(archive, "r:gz") as tf:
        names = set(tf.getnames())
    missing = [name for name in sorted(required) if prefix + name not in names]
    if missing:
        raise SystemExit(f"sdist missing required publication files: {missing}")
    forbidden = [n for n in names if "__pycache__" in n or n.endswith((".pyc", ".sqlite", ".db", ".log"))]
    if forbidden:
        raise SystemExit(f"sdist contains runtime/build junk: {forbidden[:10]}")
    print(f"SDIST VERIFY PASS: {archive.name}; onboarding + normative + release files present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

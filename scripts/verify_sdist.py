# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXPECTED_VERSION = "0.4.4a0"


def main() -> int:
    archives = sorted(DIST.glob(f"a2eo-{EXPECTED_VERSION}.tar.gz"))
    if len(archives) != 1:
        raise SystemExit(f"expected exactly one a2eo-{EXPECTED_VERSION}.tar.gz, got {[p.name for p in archives]}")
    archive = archives[0]
    prefix = f"a2eo-{EXPECTED_VERSION}/"
    required = {
        "pyproject.toml", "README.md", "README.en.md", "HANDBOOK.md", "LICENSE", "NOTICE", "COPYRIGHT",
        "RELEASE_NOTES_v0.4.4-alpha.md", "docs/zh-CN/quickstart.md", "docs/zh-CN/aip-integration.md",
        "docs/zh-CN/erpnext-demo.md", "docs/en/aip-integration.md", "spec/profile-v0.4.0-alpha.md",
        "conformance/manifest-v0.4.4-alpha.json", "conformance/aip-trust-context-invariants-v0.4.4-alpha.md",
        "conformance/erpnext-reference-invariants-v0.4.4-alpha.md", "bindings/aip/trust.py",
        "bindings/aip/trust-mapping-v0.4.4-alpha.json", "connectors/erpnext.py",
        "examples/aip_erpnext_response_loss_demo.py", "scripts/check_release_consistency.py",
        "tests/test_aip_trust_context_v044.py", "tests/test_erpnext_connector_v044.py",
        "tests/test_release_consistency_v044.py", "src/a2eo/__init__.py",
    }
    with tarfile.open(archive, "r:gz") as tf:
        names = set(tf.getnames())
    missing = [name for name in sorted(required) if prefix + name not in names]
    if missing:
        raise SystemExit(f"sdist missing required v0.4.4 files: {missing}")
    forbidden = [n for n in names if "__pycache__" in n or n.endswith((".pyc", ".sqlite", ".db", ".log"))]
    if forbidden:
        raise SystemExit(f"sdist contains runtime/build junk: {forbidden[:10]}")
    print(f"SDIST VERIFY PASS: {archive.name}; China-first + AIP trust + ERPNext files present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

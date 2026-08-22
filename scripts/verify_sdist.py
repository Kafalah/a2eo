# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXPECTED_VERSION = "0.4.5a0"


def main() -> int:
    archives = sorted(DIST.glob(f"a2eo-{EXPECTED_VERSION}.tar.gz"))
    if len(archives) != 1:
        raise SystemExit(f"expected exactly one a2eo-{EXPECTED_VERSION}.tar.gz, got {[p.name for p in archives]}")
    archive = archives[0]
    prefix = f"a2eo-{EXPECTED_VERSION}/"
    required = {
        "pyproject.toml", "README.md", "README.en.md", "HANDBOOK.md", "LICENSE", "NOTICE", "COPYRIGHT",
        "RELEASE_NOTES_v0.4.5-alpha.md", "docs/zh-CN/README.md", "docs/zh-CN/01-快速开始.md",
        "docs/zh-CN/06-AIP集成.md", "docs/zh-CN/11-ERPNext真实Demo.md", "spec/profile-v0.4.0-alpha.md",
        "conformance/manifest-v0.4.5-alpha.json", "conformance/aip-trust-context-invariants-v0.4.5-alpha.md",
        "conformance/erpnext-reference-invariants-v0.4.4-alpha.md", "bindings/aip/trust.py",
        "bindings/aip/trust-mapping-v0.4.5-alpha.json", "governance/operation.py", "connectors/erpnext.py",
        "examples/aip_erpnext_response_loss_demo.py", "scripts/check_release_consistency.py", "scripts/run_release_gate.py",
        "tests/test_aip_trust_context_v045.py", "tests/test_cn_quickstart_v045.py",
        "tests/test_release_consistency_v045.py", "src/a2eo/__init__.py", "src/a2eo/cn_quickstart.py",
    }
    with tarfile.open(archive, "r:gz") as tf:
        names = set(tf.getnames())
    missing = [name for name in sorted(required) if prefix + name not in names]
    if missing:
        raise SystemExit(f"sdist missing required v0.4.5 files: {missing}")
    forbidden = [n for n in names if "__pycache__" in n or n.endswith((".pyc", ".sqlite", ".db", ".log"))]
    if forbidden:
        raise SystemExit(f"sdist contains runtime/build junk: {forbidden[:10]}")
    print(f"SDIST VERIFY PASS: {archive.name}; Chinese primary docs + AIP Trust Context v2 + ERPNext files present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

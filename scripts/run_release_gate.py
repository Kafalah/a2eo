# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ("Core (88)", [sys.executable, "scripts/run_core_gate.py"]),
    ("Enterprise Interop (87)", [sys.executable, "scripts/run_enterprise_interop_gate.py"]),
    ("Integration (34)", [sys.executable, "scripts/run_integration_gate.py"]),
    ("Release consistency", [sys.executable, "scripts/check_release_consistency.py"]),
    ("Publication audit", [sys.executable, "scripts/audit_publication_tree.py"]),
]


def main() -> int:
    print("== A2EO v0.4.5-alpha 跨平台发布验证 ==")
    for label, command in STEPS:
        print(f"\n=== {label} ===", flush=True)
        cp = subprocess.run(command, cwd=ROOT)
        if cp.returncode:
            print(f"\n发布验证失败：{label}", file=sys.stderr)
            return cp.returncode
    print("\nRELEASE GATES PASS: 209 tests (88 + 87 + 34) + consistency + publication audit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

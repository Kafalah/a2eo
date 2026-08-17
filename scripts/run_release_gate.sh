#!/usr/bin/env bash
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="${PYTHONPATH:-.}"

echo "== A2EO v0.4.3-alpha release verification =="
echo "Gate 1/3: Core (85)"
python scripts/run_core_gate.py

echo "Gate 2/3: Enterprise Interop (51)"
python scripts/run_enterprise_interop_gate.py

echo "Gate 3/3: Integration (34)"
bash scripts/run_integration_gate.sh

echo "Release consistency"
python scripts/check_release_consistency.py

echo "RELEASE GATES PASS: 170 tests (85 + 51 + 34)"

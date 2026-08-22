# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from gate_runner import run_gate

SUITES = [
    "tests.test_demo",
    "tests.test_security_hardening",
    "tests.test_policy_hardening",
    "tests.test_reliability",
    "tests.test_effect_execution_safety",
    "tests.test_a2a_binding",
    "tests.test_mcp_binding",
    "tests.test_public_surface",
    "tests.test_delegation_governance",
    "tests.test_connector_contracts",
    "tests.test_reconciliation",
    "tests.test_delegated_execution",
    "tests.test_cn_quickstart_v045",
]

if __name__ == "__main__":
    raise SystemExit(run_gate(label="CORE", suites=SUITES, expected_total=88, suite_timeout=30))

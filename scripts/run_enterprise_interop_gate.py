# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from gate_runner import run_gate

SUITES = [
    "tests.test_aip_wire_v0201",
    "tests.test_aip_identity_mapping",
    "tests.test_aip_trust_context_v044",
    "tests.test_aip_trust_context_v045",
    "tests.test_erpnext_connector_v044",
    "tests.test_connector_spi_v04",
    "tests.test_enterprise_runtime_v04",
    "tests.test_connector_replay_regression_v04",
    "tests.test_connector_contract_v041",
    "tests.test_manual_control_v041",
    "tests.test_compensation_effect_v042",
    "tests.test_release_consistency_v044",
    "tests.test_release_consistency_v045",
]

if __name__ == "__main__":
    raise SystemExit(
        run_gate(label="ENTERPRISE INTEROP", suites=SUITES, expected_total=87, suite_timeout=30)
    )

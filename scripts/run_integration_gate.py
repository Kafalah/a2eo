# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from gate_runner import run_gate_parallel

SUITES = [
    "tests.test_distributed_multiagent",
    "tests.test_hosted_preview",
    "tests.test_external_http_connector_v041",
    "tests.test_external_compensation_v042",
]

if __name__ == "__main__":
    raise SystemExit(
        run_gate_parallel(label="INTEGRATION", suites=SUITES, expected_total=34, suite_timeout=90)
    )

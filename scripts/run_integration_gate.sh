#!/usr/bin/env bash
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
export PYTHONPATH="${PWD}:${PWD}/src${PYTHONPATH:+:${PYTHONPATH}}"
exec python scripts/run_integration_gate.py

#!/usr/bin/env bash
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
cd "$(dirname "$0")/.."
python -m a2eo.cli happy

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""Reusable A2EO Connector Conformance primitives."""

from .kit import ConnectorConformanceKit, ConformanceObservation, ConformanceReport
from .models import (
    ConformanceLevel,
    ExpectedBehavior,
    FailureVector,
    REALITY_FAILURE_MATRIX,
)
from .profile import ConnectorGuaranteeProfile, guarantee_profile_for

__all__ = [
    "ConnectorConformanceKit",
    "ConformanceObservation",
    "ConformanceReport",
    "ConformanceLevel",
    "ExpectedBehavior",
    "FailureVector",
    "REALITY_FAILURE_MATRIX",
    "ConnectorGuaranteeProfile",
    "guarantee_profile_for",
]

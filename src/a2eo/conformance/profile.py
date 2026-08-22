# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from connectors.capabilities import ConnectorCapabilities
from connectors.spi import ConnectorDescriptor, require_descriptor

from .models import ConformanceLevel


@dataclass(frozen=True)
class ConnectorGuaranteeProfile:
    operation: str
    idempotency: str
    lookup: str
    reconciliation: str
    authoritative_not_found: bool
    confirmation: str
    compensation: str
    cancellation: str
    external_reference: str
    human_resolution: str
    conformance_level: ConformanceLevel

    def to_dict(self) -> dict[str, Any]:
        raw = asdict(self)
        raw["conformance_level"] = self.conformance_level.value
        return raw


def _level(cap: ConnectorCapabilities) -> ConformanceLevel:
    if cap.supports_stable_idempotency_key and cap.supports_lookup_by_effect_key and cap.supports_compensation:
        return ConformanceLevel.L3_RECOVERABLE
    if cap.supports_stable_idempotency_key:
        return ConformanceLevel.L2_REPLAY_SAFE
    if cap.supports_lookup_by_effect_key:
        return ConformanceLevel.L1_RECONCILABLE
    return ConformanceLevel.L0_MANUAL


def profile_from_capabilities(operation: str, cap: ConnectorCapabilities) -> ConnectorGuaranteeProfile:
    cap.validate()
    if cap.supports_stable_idempotency_key:
        idempotency = "STABLE_EFFECT_KEY"
    else:
        idempotency = "NONE"
    lookup = "EFFECT_KEY" if cap.supports_lookup_by_effect_key else "NONE"
    reconciliation = "AUTOMATIC_OR_MANUAL" if cap.supports_lookup_by_effect_key else "MANUAL_ONLY"
    compensation = "SYNCHRONOUS" if cap.supports_compensation else "UNSUPPORTED"
    confirmation = "ASYNCHRONOUS" if cap.supports_async_confirmation else "SYNCHRONOUS"
    cancellation = "SUPPORTED" if cap.supports_cancellation else "UNSUPPORTED"
    external_reference = "STABLE" if cap.external_reference_stable else "BEST_EFFORT"
    return ConnectorGuaranteeProfile(
        operation=operation,
        idempotency=idempotency,
        lookup=lookup,
        reconciliation=reconciliation,
        authoritative_not_found=cap.not_found_proves_no_effect,
        confirmation=confirmation,
        compensation=compensation,
        cancellation=cancellation,
        external_reference=external_reference,
        human_resolution="A2EO_RUNTIME",
        conformance_level=_level(cap),
    )


def guarantee_profile_for(connector: Any, operation: str) -> ConnectorGuaranteeProfile:
    descriptor: ConnectorDescriptor = require_descriptor(connector)
    return profile_from_capabilities(operation, descriptor.safety_for(operation))

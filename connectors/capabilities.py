# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ConnectorCapabilities:
    """Recovery/safety guarantees for one connector operation.

    These values are trusted operation-contract guarantees.  They describe what
    A2EO is allowed to infer after transport ambiguity; they are never upgraded
    from a response body or from optimistic vendor behavior.
    """

    supports_stable_idempotency_key: bool
    supports_lookup_by_effect_key: bool
    supports_compensation: bool
    supports_dry_run: bool
    not_found_proves_no_effect: bool = False

    # Compensation is a second side effect with independent recovery guarantees.
    compensation_supports_stable_idempotency_key: bool = False
    compensation_supports_lookup_by_effect_key: bool = False
    compensation_not_found_proves_no_effect: bool = False

    # v0.4.6 Connector Contract v2 guarantees.  Defaults preserve v0.4.2 callers.
    supports_async_confirmation: bool = False
    supports_cancellation: bool = False
    external_reference_stable: bool = True

    def validate(self) -> None:
        for name, value in vars(self).items():
            if not isinstance(value, bool):
                raise ValueError(f"connector capability {name} must be boolean")
        if self.not_found_proves_no_effect and not self.supports_lookup_by_effect_key:
            raise ValueError(
                "not_found_proves_no_effect requires supports_lookup_by_effect_key=true"
            )
        if not self.supports_compensation and (
            self.compensation_supports_stable_idempotency_key
            or self.compensation_supports_lookup_by_effect_key
            or self.compensation_not_found_proves_no_effect
        ):
            raise ValueError(
                "compensation recovery guarantees require supports_compensation=true"
            )
        if (
            self.compensation_not_found_proves_no_effect
            and not self.compensation_supports_lookup_by_effect_key
        ):
            raise ValueError(
                "compensation_not_found_proves_no_effect requires "
                "compensation_supports_lookup_by_effect_key=true"
            )


def mutation_safety_mode(cap: ConnectorCapabilities) -> str:
    """Classify how A2EO may safely recover a forward mutation."""
    cap.validate()
    if cap.supports_stable_idempotency_key:
        return "AUTO_RETRY_WITH_STABLE_KEY"
    if cap.supports_lookup_by_effect_key and cap.not_found_proves_no_effect:
        return "RECONCILE_THEN_RETRY_IF_NOT_FOUND"
    if cap.supports_lookup_by_effect_key:
        return "RECONCILE_FOUND_ONLY_MANUAL_ON_ABSENCE"
    return "MANUAL_RECONCILIATION_REQUIRED"


def compensation_safety_mode(cap: ConnectorCapabilities) -> str:
    """Classify recovery for compensation itself, which is also a side effect."""
    cap.validate()
    if not cap.supports_compensation:
        return "COMPENSATION_NOT_SUPPORTED"
    if cap.compensation_supports_stable_idempotency_key:
        return "AUTO_RETRY_COMPENSATION_WITH_STABLE_KEY"
    if (
        cap.compensation_supports_lookup_by_effect_key
        and cap.compensation_not_found_proves_no_effect
    ):
        return "RECONCILE_COMPENSATION_THEN_RETRY_IF_NOT_FOUND"
    if cap.compensation_supports_lookup_by_effect_key:
        return "RECONCILE_COMPENSATION_FOUND_ONLY_MANUAL_ON_ABSENCE"
    return "MANUAL_COMPENSATION_RECONCILIATION_REQUIRED"

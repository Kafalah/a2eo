# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ConnectorCapabilities:
    """Recovery/safety guarantees for one connector operation.

    These flags are trusted contract guarantees, not implementation wishes.
    Compensation has its own recovery window: declaring that an operation can
    be compensated does *not* imply that compensation replay is safe.
    """

    supports_stable_idempotency_key: bool
    supports_lookup_by_effect_key: bool
    supports_compensation: bool
    supports_dry_run: bool
    not_found_proves_no_effect: bool = False

    # Compensation-as-an-Effect recovery guarantees. These are deliberately
    # independent from the forward mutation guarantees above.
    compensation_supports_stable_idempotency_key: bool = False
    compensation_supports_lookup_by_effect_key: bool = False
    compensation_not_found_proves_no_effect: bool = False

    def validate(self) -> None:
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

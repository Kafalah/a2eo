# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from governance.operation import CanonicalOperationError, normalize_amount, normalize_currency


@dataclass(frozen=True)
class DelegationDecision:
    allowed: bool
    code: str
    reason: str


def _dt(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def evaluate_delegation(
    grant: dict[str, Any],
    *,
    tenant_id: str,
    delegate_agent_id: str,
    action: str,
    resource_id: str,
    amount: float | None = None,
    currency: str | None = None,
    now: datetime | None = None,
) -> DelegationDecision:
    """Evaluate a server-resolved delegation grant.

    Security rule: callers provide only a `delegation_ref`; the trusted runtime resolves
    the referenced grant. A self-asserted grant object from an Agent message MUST NOT be
    accepted as authority.
    """
    n = now or datetime.now(timezone.utc)
    if grant.get("status") != "ACTIVE":
        return DelegationDecision(False, "DELEGATION_INACTIVE", "delegation is not active")
    if grant.get("tenant_id") != tenant_id:
        return DelegationDecision(False, "DELEGATION_TENANT_MISMATCH", "delegation belongs to another tenant")
    if grant.get("delegate_agent_id") != delegate_agent_id:
        return DelegationDecision(False, "DELEGATION_SUBJECT_MISMATCH", "delegation does not authorize this agent")
    try:
        if _dt(str(grant["expires_at"])) <= n:
            return DelegationDecision(False, "DELEGATION_EXPIRED", "delegation has expired")
    except Exception:
        return DelegationDecision(False, "DELEGATION_INVALID", "delegation expiry is invalid")

    actions = set(grant.get("allowed_actions") or [])
    if action not in actions:
        return DelegationDecision(False, "DELEGATION_ACTION_DENIED", f"action {action} is not delegated")

    prefixes = list(grant.get("resource_prefixes") or [])
    if prefixes and not any(resource_id.startswith(p) for p in prefixes):
        return DelegationDecision(False, "DELEGATION_RESOURCE_DENIED", "resource is outside delegated scope")

    try:
        amount_value = normalize_amount(amount)
        currency_value = normalize_currency(currency, required=amount_value is not None)
        if amount_value is None and currency_value is not None:
            return DelegationDecision(False, "DELEGATION_CURRENCY_INVALID", "currency cannot be supplied without amount")
        max_amount_raw = grant.get("max_amount")
        max_amount = normalize_amount(max_amount_raw) if max_amount_raw is not None else None
        grant_currency_raw = grant.get("currency")
        grant_currency = normalize_currency(grant_currency_raw, required=max_amount is not None) if grant_currency_raw is not None or max_amount is not None else None
    except CanonicalOperationError as exc:
        return DelegationDecision(False, "DELEGATION_MONEY_INVALID", str(exc))
    if amount_value is not None and max_amount is not None and amount_value > max_amount:
        return DelegationDecision(False, "DELEGATION_AMOUNT_EXCEEDED", "amount exceeds delegated limit")
    if amount_value is not None and grant_currency and currency_value != grant_currency:
        return DelegationDecision(False, "DELEGATION_CURRENCY_MISMATCH", "currency does not match delegated limit")

    return DelegationDecision(True, "DELEGATION_ALLOWED", "delegation constraints satisfied")


def authorize_delegation_ref(
    store: Any,
    *,
    delegation_ref: str,
    tenant_id: str,
    delegate_agent_id: str,
    action: str,
    resource_id: str,
    amount: float | None = None,
    currency: str | None = None,
    now: datetime | None = None,
) -> DelegationDecision:
    """Resolve authority from trusted storage; a message-carried grant object is never authority."""
    try:
        grant = store.get_delegation(delegation_ref, tenant_id)
    except KeyError:
        return DelegationDecision(False, "DELEGATION_NOT_FOUND", "trusted delegation reference was not found")
    return evaluate_delegation(
        grant,
        tenant_id=tenant_id,
        delegate_agent_id=delegate_agent_id,
        action=action,
        resource_id=resource_id,
        amount=amount,
        currency=currency,
        now=now,
    )

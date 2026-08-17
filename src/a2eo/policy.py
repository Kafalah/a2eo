# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any
from .utils import parse_iso, utcnow


@dataclass
class PolicyDecision:
    status: str  # ALLOW / HUMAN_APPROVAL / DENY
    reason_code: str
    explanation: str
    total_cost: float | None = None
    estimated_total_hours: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PolicyEngine:
    def __init__(self, *, auto_approval_limit: float = 5000.0) -> None:
        self.auto_approval_limit = auto_approval_limit

    def evaluate(self, *, requirement: dict[str, Any], quote: dict[str, Any],
                 transport: dict[str, Any], now=None) -> PolicyDecision:
        now = now or utcnow()
        if not quote.get("approved_supplier"):
            return PolicyDecision("DENY", "SUPPLIER_NOT_APPROVED", "Supplier is not on the approved list.")
        if parse_iso(quote["quote_valid_until"]) <= now:
            return PolicyDecision("DENY", "QUOTE_EXPIRED", "Supplier quote has expired.")
        if quote["offered_quantity"] < requirement["quantity"]:
            return PolicyDecision("DENY", "INSUFFICIENT_QUANTITY", "Supplier cannot satisfy required quantity.")

        total_hours = float(quote["prep_hours"]) + float(transport["transit_hours"])
        deadline = parse_iso(requirement["required_delivery_at"])
        # Requirement carries created_at to make the feasibility check deterministic in tests.
        created = parse_iso(requirement["created_at"])
        feasible_at = created.timestamp() + total_hours * 3600
        if feasible_at > deadline.timestamp():
            return PolicyDecision(
                "DENY", "DEADLINE_MISSED",
                "Combined preparation and transit time misses the required arrival deadline.",
                estimated_total_hours=total_hours,
            )

        material_cost = quote["unit_price"] * requirement["quantity"]
        total_cost = material_cost + transport["cost"]
        if total_cost <= self.auto_approval_limit:
            return PolicyDecision("ALLOW", "WITHIN_AUTO_POLICY", "Plan satisfies demo auto-approval policy.", total_cost, total_hours)
        return PolicyDecision("HUMAN_APPROVAL", "AMOUNT_REQUIRES_APPROVAL", "Plan is feasible but exceeds auto-approval limit.", total_cost, total_hours)

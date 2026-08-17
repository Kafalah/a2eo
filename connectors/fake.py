# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

from .capabilities import ConnectorCapabilities
from .contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult


class InMemoryProcurementConnector:
    """Reference connector with stable effect-key deduplication and reconciliation."""
    capabilities = ConnectorCapabilities(True, True, True, True)
    def __init__(self) -> None:
        self.by_key: dict[str, dict[str, Any]] = {}
        self.canceled: set[str] = set()

    async def create_purchase_order(self, *, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        if effect_key in self.by_key:
            row = self.by_key[effect_key]
            return ConnectorResult(ConnectorOutcome.COMPLETED, row["external_ref"], dict(row["payload"]), retry_safe=True)
        external_ref = f"PO-{len(self.by_key)+1:06d}"
        self.by_key[effect_key] = {"external_ref": external_ref, "payload": dict(payload)}
        return ConnectorResult(ConnectorOutcome.COMPLETED, external_ref, dict(payload), retry_safe=True)

    async def lookup_purchase_order(self, *, effect_key: str) -> ReconciliationResult:
        row = self.by_key.get(effect_key)
        if not row:
            return ReconciliationResult("NOT_FOUND")
        return ReconciliationResult("FOUND", row["external_ref"], dict(row["payload"]))

    async def cancel_purchase_order(self, *, external_ref: str, reason: str) -> ConnectorResult:
        self.canceled.add(external_ref)
        return ConnectorResult(ConnectorOutcome.COMPLETED, external_ref, {"canceled": True, "reason": reason}, retry_safe=True)


class InMemoryTransportConnector:
    capabilities = ConnectorCapabilities(True, True, True, True)
    def __init__(self) -> None:
        self.by_key: dict[str, dict[str, Any]] = {}
        self.canceled: set[str] = set()

    async def book_transport(self, *, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        if effect_key in self.by_key:
            row = self.by_key[effect_key]
            return ConnectorResult(ConnectorOutcome.COMPLETED, row["external_ref"], dict(row["payload"]), retry_safe=True)
        external_ref = f"BOOK-{len(self.by_key)+1:06d}"
        self.by_key[effect_key] = {"external_ref": external_ref, "payload": dict(payload)}
        return ConnectorResult(ConnectorOutcome.COMPLETED, external_ref, dict(payload), retry_safe=True)

    async def lookup_transport_booking(self, *, effect_key: str) -> ReconciliationResult:
        row = self.by_key.get(effect_key)
        if not row:
            return ReconciliationResult("NOT_FOUND")
        return ReconciliationResult("FOUND", row["external_ref"], dict(row["payload"]))

    async def cancel_transport_booking(self, *, external_ref: str, reason: str) -> ConnectorResult:
        self.canceled.add(external_ref)
        return ConnectorResult(ConnectorOutcome.COMPLETED, external_ref, {"canceled": True, "reason": reason}, retry_safe=True)

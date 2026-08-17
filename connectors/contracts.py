# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from .capabilities import ConnectorCapabilities


class ConnectorOutcome(StrEnum):
    COMPLETED = "COMPLETED"
    # Definitive business/system rejection: connector asserts the requested
    # mutation did not occur. Transport uncertainty must use UNKNOWN/exception.
    REJECTED = "REJECTED"
    UNKNOWN = "UNKNOWN"


class ReconciliationStatus(StrEnum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ConnectorResult:
    outcome: ConnectorOutcome
    external_ref: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    # Deprecated compatibility field. Runtime recovery safety MUST come from the
    # trusted ConnectorDescriptor operation contract, never from a response body.
    retry_safe: bool = False


@dataclass(frozen=True)
class ReconciliationResult:
    status: ReconciliationStatus | str
    external_ref: str | None = None
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        try:
            normalized = ReconciliationStatus(self.status)
        except ValueError as exc:
            raise ValueError(f"invalid reconciliation status: {self.status}") from exc
        object.__setattr__(self, "status", normalized)


class ProcurementConnector(Protocol):
    """Legacy operation-specific procurement connector contract."""
    capabilities: ConnectorCapabilities
    async def create_purchase_order(self, *, effect_key: str, payload: dict[str, Any]) -> ConnectorResult: ...
    async def lookup_purchase_order(self, *, effect_key: str) -> ReconciliationResult: ...
    async def cancel_purchase_order(self, *, external_ref: str, reason: str) -> ConnectorResult: ...


class TransportConnector(Protocol):
    """Legacy operation-specific transport connector contract."""
    capabilities: ConnectorCapabilities
    async def book_transport(self, *, effect_key: str, payload: dict[str, Any]) -> ConnectorResult: ...
    async def lookup_transport_booking(self, *, effect_key: str) -> ReconciliationResult: ...
    async def cancel_transport_booking(self, *, external_ref: str, reason: str) -> ConnectorResult: ...

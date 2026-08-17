# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

from .capabilities import ConnectorCapabilities
from .contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult
from .sdk import EnterpriseConnectorBase
from .spi import ConnectorDescriptor


class InMemoryEnterpriseSandboxConnector(EnterpriseConnectorBase):
    """Deterministic enterprise sandbox adapter for SPI/recovery validation.

    It is intentionally vendor-neutral and does not claim SAP/用友/金蝶/WMS/TMS
    compatibility. Its purpose is to prove the Connector SPI and recovery rules.
    """

    def __init__(
        self,
        *,
        connector_id: str = "sandbox-enterprise-1",
        system_type: str = "ERP",
        operations: set[str] | None = None,
        capabilities: ConnectorCapabilities | None = None,
        operation_capabilities: dict[str, ConnectorCapabilities] | None = None,
    ) -> None:
        ops = frozenset(operations or {"purchase_order.create", "transport.book"})
        default_cap = capabilities or ConnectorCapabilities(
            supports_stable_idempotency_key=True,
            supports_lookup_by_effect_key=True,
            supports_compensation=True,
            supports_dry_run=True,
        )
        per_operation = operation_capabilities or {op: default_cap for op in ops}
        self.descriptor = ConnectorDescriptor(
            connector_id=connector_id,
            system_type=system_type,
            operations=ops,
            operation_contracts=per_operation,
        )
        self.by_key: dict[tuple[str, str], dict[str, Any]] = {}
        self.compensated: set[str] = set()
        self.compensations_by_key: dict[tuple[str, str], dict[str, Any]] = {}
        self.dry_runs: list[dict[str, Any]] = []

    async def execute(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        self._require_operation(operation)
        key = (operation, effect_key)
        if key in self.by_key:
            row = self.by_key[key]
            if row["payload"] != payload:
                raise ValueError("same effect_key reused with different payload")
            return ConnectorResult(
                ConnectorOutcome.COMPLETED,
                external_ref=row["external_ref"],
                data=dict(row["payload"]),
                retry_safe=self.descriptor.safety_for(operation).supports_stable_idempotency_key,
            )
        external_ref = f"SBX-{len(self.by_key) + 1:06d}"
        self.by_key[key] = {"external_ref": external_ref, "payload": dict(payload)}
        return ConnectorResult(
            ConnectorOutcome.COMPLETED,
            external_ref=external_ref,
            data=dict(payload),
            retry_safe=self.descriptor.safety_for(operation).supports_stable_idempotency_key,
        )

    async def lookup(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        self._require_operation(operation)
        if not self.descriptor.safety_for(operation).supports_lookup_by_effect_key:
            return ReconciliationResult("UNKNOWN")
        row = self.by_key.get((operation, effect_key))
        if row is None:
            return ReconciliationResult("NOT_FOUND")
        return ReconciliationResult("FOUND", external_ref=row["external_ref"], data=dict(row["payload"]))

    async def compensate(
        self,
        *,
        operation: str,
        effect_key: str,
        external_ref: str,
        reason: str,
        payload: dict[str, Any] | None = None,
    ) -> ConnectorResult:
        cap = self._require_operation(operation)
        if not cap.supports_compensation:
            return await super().compensate(
                operation=operation,
                effect_key=effect_key,
                external_ref=external_ref,
                reason=reason,
                payload=payload,
            )
        key = (operation, effect_key)
        requested = {"source_external_ref": external_ref, "reason": reason, "payload": dict(payload or {})}
        existing = self.compensations_by_key.get(key)
        if existing is not None:
            if existing["request"] != requested:
                raise ValueError("same compensation effect_key reused with different request")
            return ConnectorResult(
                ConnectorOutcome.COMPLETED,
                external_ref=existing["external_ref"],
                data=dict(existing["data"]),
            )
        for existing_key, row in self.compensations_by_key.items():
            if existing_key[0] == operation and row["request"]["source_external_ref"] == external_ref:
                raise ValueError(
                    "source external effect already has a compensation under a different effect_key"
                )
        compensation_ref = f"SBX-COMP-{len(self.compensations_by_key) + 1:06d}"
        data = {"compensated": True, "reason": reason, "source_external_ref": external_ref}
        self.compensations_by_key[key] = {
            "external_ref": compensation_ref,
            "request": requested,
            "data": data,
        }
        self.compensated.add(external_ref)
        return ConnectorResult(ConnectorOutcome.COMPLETED, external_ref=compensation_ref, data=data)

    async def lookup_compensation(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        cap = self._require_operation(operation)
        if not cap.compensation_supports_lookup_by_effect_key:
            return await super().lookup_compensation(operation=operation, effect_key=effect_key)
        row = self.compensations_by_key.get((operation, effect_key))
        if row is None:
            return ReconciliationResult("NOT_FOUND")
        return ReconciliationResult("FOUND", external_ref=row["external_ref"], data=dict(row["data"]))

    async def dry_run(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        self._require_operation(operation)
        if not self.descriptor.safety_for(operation).supports_dry_run:
            return await super().dry_run(operation=operation, effect_key=effect_key, payload=payload)
        record = {"operation": operation, "effect_key": effect_key, "payload": dict(payload)}
        self.dry_runs.append(record)
        return ConnectorResult(
            ConnectorOutcome.COMPLETED,
            external_ref=None,
            data={"would_execute": True, **record},
            retry_safe=True,
        )


class ERPSandboxConnector(InMemoryEnterpriseSandboxConnector):
    """Vendor-neutral ERP sandbox profile for procurement-side mutations."""

    def __init__(self, *, connector_id: str = "sandbox-erp-1", capabilities: ConnectorCapabilities | None = None) -> None:
        super().__init__(
            connector_id=connector_id,
            system_type="ERP",
            operations={"purchase_order.create"},
            capabilities=capabilities,
        )


class WMSSandboxConnector(InMemoryEnterpriseSandboxConnector):
    """Vendor-neutral WMS sandbox profile for inventory/receipt validation."""

    def __init__(self, *, connector_id: str = "sandbox-wms-1", capabilities: ConnectorCapabilities | None = None) -> None:
        super().__init__(
            connector_id=connector_id,
            system_type="WMS",
            operations={"inventory.reserve", "goods_receipt.record"},
            capabilities=capabilities,
        )


class TMSSandboxConnector(InMemoryEnterpriseSandboxConnector):
    """Vendor-neutral TMS sandbox profile for transport booking validation."""

    def __init__(self, *, connector_id: str = "sandbox-tms-1", capabilities: ConnectorCapabilities | None = None) -> None:
        super().__init__(
            connector_id=connector_id,
            system_type="TMS",
            operations={"transport.book"},
            capabilities=capabilities,
        )

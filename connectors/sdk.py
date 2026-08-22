# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping

from .capabilities import ConnectorCapabilities
from .contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult
from .spi import ConnectorDescriptor, ConnectorContractError, require_descriptor


class EnterpriseConnectorBase(ABC):
    """Python SDK base for deterministic ERP/WMS/TMS/MES connectors.

    The SDK deliberately performs no hidden retry. Forward mutations and their
    compensations are separate side effects with separate recovery guarantees.
    """

    descriptor: ConnectorDescriptor

    def _require_operation(self, operation: str) -> ConnectorCapabilities:
        return require_descriptor(self).safety_for(operation)

    @abstractmethod
    async def execute(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        raise NotImplementedError

    async def lookup(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        cap = self._require_operation(operation)
        if cap.supports_lookup_by_effect_key:
            raise ConnectorContractError(
                "operation declares lookup-by-effect-key support but did not implement lookup()"
            )
        return ReconciliationResult("UNKNOWN")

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
        if cap.supports_compensation:
            raise ConnectorContractError(
                "operation declares compensation support but did not implement compensate()"
            )
        return ConnectorResult(
            ConnectorOutcome.REJECTED,
            external_ref=external_ref,
            data={"reason": "COMPENSATION_NOT_SUPPORTED", "effect_key": effect_key},
        )

    async def lookup_compensation(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        cap = self._require_operation(operation)
        if cap.compensation_supports_lookup_by_effect_key:
            raise ConnectorContractError(
                "operation declares compensation lookup support but did not implement lookup_compensation()"
            )
        return ReconciliationResult("UNKNOWN")

    async def dry_run(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        cap = self._require_operation(operation)
        if cap.supports_dry_run:
            raise ConnectorContractError("operation declares dry-run support but did not implement dry_run()")
        return ConnectorResult(
            ConnectorOutcome.REJECTED,
            data={"reason": "DRY_RUN_NOT_SUPPORTED"},
        )


def descriptor_from_contract(contract: Mapping[str, Any]) -> ConnectorDescriptor:
    """Build and validate a descriptor from v0.4.2 or v0.4.6 machine contracts.

    v0.4.6 adds three operation guarantees and a derived ``guarantee_profiles``
    section.  The profile is never trusted blindly: it is recomputed from the
    safety flags and must match exactly.
    """
    from .spi import CURRENT_CONTRACT_VERSION, LEGACY_CONTRACT_VERSION

    if not isinstance(contract, Mapping):
        raise ConnectorContractError("connector contract must be an object")
    version = contract.get("contract_version")
    if version not in {LEGACY_CONTRACT_VERSION, CURRENT_CONTRACT_VERSION}:
        raise ConnectorContractError("unsupported connector contract_version")

    required = {"contract_version", "connector_id", "system_type", "operations", "operation_contracts"}
    if version == CURRENT_CONTRACT_VERSION:
        required.add("guarantee_profiles")
    missing = required - set(contract)
    if missing:
        raise ConnectorContractError(f"connector contract missing fields: {sorted(missing)}")
    extra = set(contract) - required
    if extra:
        raise ConnectorContractError(f"connector contract has unsupported fields: {sorted(extra)}")

    connector_id = contract["connector_id"]
    if not isinstance(connector_id, str) or not connector_id.strip():
        raise ConnectorContractError("connector_id must be a non-empty string")
    raw_operations = contract["operations"]
    if not isinstance(raw_operations, (list, tuple)) or not raw_operations:
        raise ConnectorContractError("operations must be a non-empty array")
    if any(not isinstance(x, str) or not x.strip() for x in raw_operations):
        raise ConnectorContractError("operations must contain non-empty strings")
    if len(set(raw_operations)) != len(raw_operations):
        raise ConnectorContractError("operations must be unique")
    operations = frozenset(raw_operations)
    system_type = contract["system_type"]
    if system_type not in {"ERP", "WMS", "TMS", "MES", "OTHER"}:
        raise ConnectorContractError("unsupported system_type")
    raw_contracts = contract["operation_contracts"]
    if not isinstance(raw_contracts, Mapping):
        raise ConnectorContractError("operation_contracts must be an object")

    legacy_flags = (
        "supports_stable_idempotency_key",
        "supports_lookup_by_effect_key",
        "supports_compensation",
        "supports_dry_run",
        "not_found_proves_no_effect",
        "compensation_supports_stable_idempotency_key",
        "compensation_supports_lookup_by_effect_key",
        "compensation_not_found_proves_no_effect",
    )
    v2_flags = legacy_flags + (
        "supports_async_confirmation",
        "supports_cancellation",
        "external_reference_stable",
    )
    required_flags = v2_flags if version == CURRENT_CONTRACT_VERSION else legacy_flags
    parsed: dict[str, ConnectorCapabilities] = {}
    for operation, raw in raw_contracts.items():
        if not isinstance(operation, str) or not operation.strip():
            raise ConnectorContractError("operation_contracts keys must be non-empty strings")
        if not isinstance(raw, Mapping):
            raise ConnectorContractError(f"operation contract {operation} must be an object")
        extra_flags = set(raw) - set(required_flags)
        if extra_flags:
            raise ConnectorContractError(
                f"operation contract {operation} has unsupported fields: {sorted(extra_flags)}"
            )
        missing_flags = set(required_flags) - set(raw)
        if missing_flags:
            raise ConnectorContractError(
                f"operation contract {operation} missing fields: {sorted(missing_flags)}"
            )
        values = {name: raw[name] for name in required_flags}
        if any(not isinstance(value, bool) for value in values.values()):
            raise ConnectorContractError(f"operation contract {operation} safety flags must be booleans")
        if version == LEGACY_CONTRACT_VERSION:
            values.update(
                supports_async_confirmation=False,
                supports_cancellation=False,
                external_reference_stable=True,
            )
        cap = ConnectorCapabilities(**values)
        try:
            cap.validate()
        except ValueError as exc:
            raise ConnectorContractError(str(exc)) from exc
        parsed[operation] = cap

    descriptor = ConnectorDescriptor(
        connector_id=connector_id,
        system_type=system_type,
        operations=operations,
        operation_contracts=parsed,
        contract_version=version,
    )

    class _Holder:
        pass

    holder = _Holder()
    holder.descriptor = descriptor
    descriptor = require_descriptor(holder)
    if version == CURRENT_CONTRACT_VERSION:
        expected_profiles = descriptor.to_contract_dict()["guarantee_profiles"]
        if contract["guarantee_profiles"] != expected_profiles:
            raise ConnectorContractError("guarantee_profiles do not match operation safety guarantees")
    return descriptor

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Protocol

from .capabilities import ConnectorCapabilities
from .contracts import ConnectorResult, ReconciliationResult


LEGACY_CONTRACT_VERSION = "0.4.2"
CURRENT_CONTRACT_VERSION = "0.4.6"
SUPPORTED_CONTRACT_VERSIONS = frozenset({LEGACY_CONTRACT_VERSION, CURRENT_CONTRACT_VERSION})


class ConnectorContractError(RuntimeError):
    """Raised when a connector does not satisfy the declared Enterprise Connector SPI."""


@dataclass(frozen=True)
class ConnectorDescriptor:
    connector_id: str
    system_type: str
    operations: frozenset[str]
    capabilities: ConnectorCapabilities | None = None
    operation_contracts: Mapping[str, ConnectorCapabilities] = field(default_factory=dict)
    contract_version: str = CURRENT_CONTRACT_VERSION

    def supports(self, operation: str) -> bool:
        return operation in self.operations

    def safety_for(self, operation: str) -> ConnectorCapabilities:
        if operation not in self.operations:
            raise ConnectorContractError(
                f"connector {self.connector_id} does not support operation {operation}"
            )
        if self.operation_contracts:
            cap = self.operation_contracts.get(operation)
            if cap is None:
                raise ConnectorContractError(
                    f"connector {self.connector_id} has no safety contract for operation {operation}"
                )
        elif self.capabilities is not None:
            cap = self.capabilities
        else:
            raise ConnectorContractError(
                f"connector {self.connector_id} must declare per-operation safety contracts"
            )
        try:
            cap.validate()
        except ValueError as exc:
            raise ConnectorContractError(str(exc)) from exc
        return cap

    @staticmethod
    def _encode_capability(cap: ConnectorCapabilities, *, version: str) -> dict[str, bool]:
        raw = {
            "supports_stable_idempotency_key": cap.supports_stable_idempotency_key,
            "supports_lookup_by_effect_key": cap.supports_lookup_by_effect_key,
            "supports_compensation": cap.supports_compensation,
            "supports_dry_run": cap.supports_dry_run,
            "not_found_proves_no_effect": cap.not_found_proves_no_effect,
            "compensation_supports_stable_idempotency_key": cap.compensation_supports_stable_idempotency_key,
            "compensation_supports_lookup_by_effect_key": cap.compensation_supports_lookup_by_effect_key,
            "compensation_not_found_proves_no_effect": cap.compensation_not_found_proves_no_effect,
        }
        if version == CURRENT_CONTRACT_VERSION:
            raw.update(
                supports_async_confirmation=cap.supports_async_confirmation,
                supports_cancellation=cap.supports_cancellation,
                external_reference_stable=cap.external_reference_stable,
            )
        return raw

    def to_contract_dict(self) -> dict[str, Any]:
        operation_contracts = {
            op: self._encode_capability(self.safety_for(op), version=self.contract_version)
            for op in sorted(self.operations)
        }
        contract: dict[str, Any] = {
            "contract_version": self.contract_version,
            "connector_id": self.connector_id,
            "system_type": self.system_type,
            "operations": sorted(self.operations),
            "operation_contracts": operation_contracts,
        }
        if self.contract_version == CURRENT_CONTRACT_VERSION:
            # Derived profiles are included in the machine contract so operators
            # can read guarantees without reverse-engineering boolean combinations.
            from a2eo.conformance.profile import profile_from_capabilities

            contract["guarantee_profiles"] = {
                op: profile_from_capabilities(op, self.safety_for(op)).to_dict()
                for op in sorted(self.operations)
            }
        return contract


class EnterpriseConnector(Protocol):
    """Vendor-neutral Connector SPI used by the enterprise runtime."""

    descriptor: ConnectorDescriptor

    async def execute(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult: ...
    async def lookup(self, *, operation: str, effect_key: str) -> ReconciliationResult: ...
    async def compensate(
        self,
        *,
        operation: str,
        effect_key: str,
        external_ref: str,
        reason: str,
        payload: dict[str, Any] | None = None,
    ) -> ConnectorResult: ...
    async def lookup_compensation(self, *, operation: str, effect_key: str) -> ReconciliationResult: ...
    async def dry_run(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult: ...


def require_descriptor(connector: Any) -> ConnectorDescriptor:
    descriptor = getattr(connector, "descriptor", None)
    if not isinstance(descriptor, ConnectorDescriptor):
        raise ConnectorContractError("connector must expose a ConnectorDescriptor as .descriptor")
    if descriptor.contract_version not in SUPPORTED_CONTRACT_VERSIONS:
        raise ConnectorContractError(
            f"unsupported connector contract_version: {descriptor.contract_version!r}"
        )
    if not isinstance(descriptor.connector_id, str) or not descriptor.connector_id.strip():
        raise ConnectorContractError("connector_id must be a non-empty string")
    if descriptor.system_type not in {"ERP", "WMS", "TMS", "MES", "OTHER"}:
        raise ConnectorContractError(f"unsupported system_type: {descriptor.system_type!r}")
    if not descriptor.operations:
        raise ConnectorContractError("connector must declare at least one supported operation")
    if any(not isinstance(op, str) or not op.strip() for op in descriptor.operations):
        raise ConnectorContractError("operations must contain non-empty strings")
    if descriptor.operation_contracts:
        extra = set(descriptor.operation_contracts) - set(descriptor.operations)
        missing = set(descriptor.operations) - set(descriptor.operation_contracts)
        if extra:
            raise ConnectorContractError(f"operation contracts declare unsupported operations: {sorted(extra)}")
        if missing:
            raise ConnectorContractError(f"missing operation safety contracts: {sorted(missing)}")
    elif descriptor.capabilities is not None and len(descriptor.operations) != 1:
        raise ConnectorContractError(
            "legacy connector-wide capabilities are allowed only for a single operation; "
            "multi-operation connectors must declare operation_contracts"
        )
    for operation in descriptor.operations:
        descriptor.safety_for(operation)
    return descriptor


def require_operation(connector: Any, operation: str) -> ConnectorDescriptor:
    descriptor = require_descriptor(connector)
    descriptor.safety_for(operation)
    return descriptor


def operation_capabilities(connector: Any, operation: str) -> ConnectorCapabilities:
    return require_operation(connector, operation).safety_for(operation)


def legacy_capabilities(connector: Any) -> ConnectorCapabilities:
    """Read capabilities from legacy operation-specific connectors, failing closed."""
    capabilities = getattr(connector, "capabilities", None)
    if not isinstance(capabilities, ConnectorCapabilities):
        raise ConnectorContractError(
            "connector must explicitly declare ConnectorCapabilities; replay safety is never assumed"
        )
    try:
        capabilities.validate()
    except ValueError as exc:
        raise ConnectorContractError(str(exc)) from exc
    return capabilities

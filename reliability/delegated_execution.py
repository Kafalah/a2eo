# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

from connectors.contracts import ConnectorOutcome
from connectors.spi import legacy_capabilities
from governance.delegation import authorize_delegation_ref
from governance.operation import CanonicalOperation, CanonicalOperationError
from hosted.store import Store
from reliability.effects import DefinitiveNoEffect, execute_effect


class DelegatedExecutionDenied(RuntimeError):
    def __init__(self, code: str, reason: str):
        super().__init__(f"{code}: {reason}")
        self.code = code
        self.reason = reason


def _operation(
    store: Store, *, task_id: str, tenant_id: str, action: str, resource_id: str,
    amount: Any, currency: Any, payload: dict[str, Any],
) -> CanonicalOperation:
    try:
        return CanonicalOperation.build(
            store, task_id=task_id, tenant_id=tenant_id, action=action, resource_id=resource_id,
            amount=amount, currency=currency, payload=payload,
        )
    except CanonicalOperationError as exc:
        raise DelegatedExecutionDenied("CANONICAL_OPERATION_INVALID", str(exc)) from exc


def _delegation_tenant_decision(store: Store, delegation_ref: str, operation: CanonicalOperation, delegate_agent_id: str):
    try:
        grant = store.get_delegation(delegation_ref)
    except KeyError:
        return authorize_delegation_ref(
            store, delegation_ref=delegation_ref, tenant_id=operation.tenant_id, delegate_agent_id=delegate_agent_id,
            action=operation.action, resource_id=operation.resource_id, amount=operation.amount, currency=operation.currency,
        )
    if grant.get("tenant_id") != operation.tenant_id:
        from governance.delegation import DelegationDecision
        return DelegationDecision(False, "DELEGATION_TENANT_MISMATCH", "delegation tenant does not match task/authority tenant")
    return authorize_delegation_ref(
        store, delegation_ref=delegation_ref, tenant_id=operation.tenant_id, delegate_agent_id=delegate_agent_id,
        action=operation.action, resource_id=operation.resource_id, amount=operation.amount, currency=operation.currency,
    )


async def _execute_canonical_operation(
    *, store: Store, connector: Any, task_id: str, worker_id: str, lease_token: int,
    effect_key: str, operation: CanonicalOperation, execution_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    async def invoke(key: str):
        if operation.action == "purchase_order.create":
            result = await connector.create_purchase_order(effect_key=key, payload=operation.payload)
        elif operation.action == "transport.book":
            result = await connector.book_transport(effect_key=key, payload=operation.payload)
        else:
            raise RuntimeError(f"unsupported delegated operation: {operation.action}")
        if result.outcome == ConnectorOutcome.REJECTED:
            raise DefinitiveNoEffect(
                str(result.data.get("code", "CONNECTOR_REJECTED")),
                str(result.data.get("reason", "connector rejected operation and reports no effect")),
                dict(result.data),
            )
        if result.outcome != ConnectorOutcome.COMPLETED or not result.external_ref:
            raise RuntimeError(f"connector did not confirm {operation.action}: {result.outcome}")
        return result.external_ref, result.data

    capabilities = legacy_capabilities(connector)
    out = await execute_effect(
        store=store, task_id=task_id, worker_id=worker_id, lease_token=lease_token,
        effect_key=effect_key, effect_type=operation.action, request=operation.document(),
        invoke=invoke, downstream_retry_safe=capabilities.supports_stable_idempotency_key,
        execution_context=execution_context,
    )
    return out.effect


async def create_purchase_order_with_delegation(
    *, store: Store, connector: Any, task_id: str, worker_id: str, lease_token: int,
    delegation_ref: str, tenant_id: str, delegate_agent_id: str,
    resource_id: str, amount: float, currency: str, payload: dict[str, Any],
) -> dict[str, Any]:
    operation = _operation(
        store, task_id=task_id, tenant_id=tenant_id, action="purchase_order.create", resource_id=resource_id,
        amount=amount, currency=currency, payload=payload,
    )
    decision = _delegation_tenant_decision(store, delegation_ref, operation, delegate_agent_id)
    store.event(task_id, "delegation.decision", {
        "delegation_ref": delegation_ref, "action": operation.action,
        "canonical_operation_hash": operation.digest(), "allowed": decision.allowed, "code": decision.code,
    })
    if not decision.allowed:
        raise DelegatedExecutionDenied(decision.code, decision.reason)
    effect_key = f"{task_id}:{operation.action}:{resource_id}"
    return await _execute_canonical_operation(
        store=store, connector=connector, task_id=task_id, worker_id=worker_id, lease_token=lease_token,
        effect_key=effect_key, operation=operation,
    )


async def book_transport_with_delegation(
    *, store: Store, connector: Any, task_id: str, worker_id: str, lease_token: int,
    delegation_ref: str, tenant_id: str, delegate_agent_id: str,
    resource_id: str, amount: float, currency: str, payload: dict[str, Any],
) -> dict[str, Any]:
    operation = _operation(
        store, task_id=task_id, tenant_id=tenant_id, action="transport.book", resource_id=resource_id,
        amount=amount, currency=currency, payload=payload,
    )
    decision = _delegation_tenant_decision(store, delegation_ref, operation, delegate_agent_id)
    store.event(task_id, "delegation.decision", {
        "delegation_ref": delegation_ref, "action": operation.action,
        "canonical_operation_hash": operation.digest(), "allowed": decision.allowed, "code": decision.code,
    })
    if not decision.allowed:
        raise DelegatedExecutionDenied(decision.code, decision.reason)
    effect_key = f"{task_id}:{operation.action}:{resource_id}"
    return await _execute_canonical_operation(
        store=store, connector=connector, task_id=task_id, worker_id=worker_id, lease_token=lease_token,
        effect_key=effect_key, operation=operation,
    )


async def create_purchase_order_with_aip_trust(
    *, store: Store, connector: Any, task_id: str, worker_id: str, lease_token: int,
    delegation_ref: str, tenant_id: str, trust_context: Any,
    resource_id: str, amount: float, currency: str, payload: dict[str, Any],
) -> dict[str, Any]:
    """AIP Trust -> Canonical Operation -> enterprise authority -> Effect -> connector."""
    from bindings.aip import bind_aip_enterprise_authority

    operation = _operation(
        store, task_id=task_id, tenant_id=tenant_id, action="purchase_order.create", resource_id=resource_id,
        amount=amount, currency=currency, payload=payload,
    )
    authority = bind_aip_enterprise_authority(
        store, delegation_ref=delegation_ref, trust_context=trust_context, operation=operation,
    )
    evidence = authority.evidence()
    store.event(task_id, "aip.trust_context.bound", {
        "principal": evidence["trust"].get("principal_id"),
        "channel": evidence["trust"].get("channel"),
        "delegation_ref": delegation_ref,
        "canonical_operation_hash": operation.digest(),
        "evidence_hash": evidence["evidence_hash"],
    })
    store.event(task_id, "authorization.decision", evidence["authorization"] | {
        "delegation_ref": delegation_ref,
        "issuer_principal": authority.issuer_principal,
        "delegation_tenant_id": authority.delegation_tenant_id,
    })
    if not authority.decision.allowed:
        raise DelegatedExecutionDenied(authority.decision.code, authority.decision.reason)

    effect_key = f"{task_id}:{operation.action}:{resource_id}"
    return await _execute_canonical_operation(
        store=store, connector=connector, task_id=task_id, worker_id=worker_id, lease_token=lease_token,
        effect_key=effect_key, operation=operation, execution_context=evidence,
    )

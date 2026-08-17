# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

from connectors.contracts import ConnectorOutcome
from connectors.spi import legacy_capabilities
from governance.delegation import authorize_delegation_ref
from hosted.store import Store
from reliability.effects import DefinitiveNoEffect, execute_effect


class DelegatedExecutionDenied(RuntimeError):
    def __init__(self, code: str, reason: str):
        super().__init__(f"{code}: {reason}")
        self.code = code
        self.reason = reason


async def create_purchase_order_with_delegation(
    *, store: Store, connector: Any, task_id: str, worker_id: str, lease_token: int,
    delegation_ref: str, tenant_id: str, delegate_agent_id: str,
    resource_id: str, amount: float, currency: str, payload: dict[str, Any],
) -> dict[str, Any]:
    decision = authorize_delegation_ref(
        store, delegation_ref=delegation_ref, tenant_id=tenant_id, delegate_agent_id=delegate_agent_id,
        action="purchase_order.create", resource_id=resource_id, amount=amount, currency=currency,
    )
    store.event(task_id, "delegation.decision", {"delegation_ref": delegation_ref, "action": "purchase_order.create", "allowed": decision.allowed, "code": decision.code})
    if not decision.allowed:
        raise DelegatedExecutionDenied(decision.code, decision.reason)

    effect_key = f"{task_id}:purchase_order.create:{resource_id}"

    async def invoke(key: str):
        result = await connector.create_purchase_order(effect_key=key, payload=payload)
        if result.outcome == ConnectorOutcome.REJECTED:
            raise DefinitiveNoEffect(
                str(result.data.get("code", "CONNECTOR_REJECTED")),
                str(result.data.get("reason", "connector rejected PO creation and reports no effect")),
                dict(result.data),
            )
        if result.outcome != ConnectorOutcome.COMPLETED or not result.external_ref:
            raise RuntimeError(f"connector did not confirm PO creation: {result.outcome}")
        return result.external_ref, result.data

    capabilities = legacy_capabilities(connector)
    out = await execute_effect(
        store=store, task_id=task_id, worker_id=worker_id, lease_token=lease_token,
        effect_key=effect_key, effect_type="purchase_order.create", request=payload,
        invoke=invoke, downstream_retry_safe=capabilities.supports_stable_idempotency_key,
    )
    return out.effect


async def book_transport_with_delegation(
    *, store: Store, connector: Any, task_id: str, worker_id: str, lease_token: int,
    delegation_ref: str, tenant_id: str, delegate_agent_id: str,
    resource_id: str, amount: float, currency: str, payload: dict[str, Any],
) -> dict[str, Any]:
    decision = authorize_delegation_ref(
        store, delegation_ref=delegation_ref, tenant_id=tenant_id, delegate_agent_id=delegate_agent_id,
        action="transport.book", resource_id=resource_id, amount=amount, currency=currency,
    )
    store.event(task_id, "delegation.decision", {"delegation_ref": delegation_ref, "action": "transport.book", "allowed": decision.allowed, "code": decision.code})
    if not decision.allowed:
        raise DelegatedExecutionDenied(decision.code, decision.reason)

    effect_key = f"{task_id}:transport.book:{resource_id}"

    async def invoke(key: str):
        result = await connector.book_transport(effect_key=key, payload=payload)
        if result.outcome == ConnectorOutcome.REJECTED:
            raise DefinitiveNoEffect(
                str(result.data.get("code", "CONNECTOR_REJECTED")),
                str(result.data.get("reason", "connector rejected booking and reports no effect")),
                dict(result.data),
            )
        if result.outcome != ConnectorOutcome.COMPLETED or not result.external_ref:
            raise RuntimeError(f"connector did not confirm booking: {result.outcome}")
        return result.external_ref, result.data

    capabilities = legacy_capabilities(connector)
    out = await execute_effect(
        store=store, task_id=task_id, worker_id=worker_id, lease_token=lease_token,
        effect_key=effect_key, effect_type="transport.book", request=payload,
        invoke=invoke, downstream_retry_safe=capabilities.supports_stable_idempotency_key,
    )
    return out.effect

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from connectors.contracts import ConnectorOutcome
from connectors.spi import (
    ConnectorContractError,
    EnterpriseConnector,
    operation_capabilities,
    require_operation,
)
from hosted.store import Store
from reliability.effects import DefinitiveNoEffect, EffectExecutionResult, execute_effect
from reliability.manual_control import (
    ManualIntervention,
    ManualResolution,
    TrustedHumanAuthority,
    require_manual_intervention,
    resolve_reserved_effect_manually,
)
from reliability.reconciliation import ReconciliationDecision, reconcile_reserved_effect


@dataclass(frozen=True)
class ShadowExecutionResult:
    connector_id: str
    operation: str
    effect_key: str
    dry_run_performed: bool
    evidence: dict[str, Any]


@dataclass(frozen=True)
class ConnectorReconciliationResult:
    decision: ReconciliationDecision
    intervention: ManualIntervention | None = None

    @property
    def outcome(self) -> str:
        return self.decision.outcome

    @property
    def reason(self) -> str:
        return self.decision.reason

    @property
    def effect(self) -> dict[str, Any]:
        return self.decision.effect


@dataclass(frozen=True)
class CompensationExecutionResult:
    source_effect: dict[str, Any]
    compensation_effect: dict[str, Any]
    replayed: bool
    external_call_performed: bool


def compensation_effect_key(source_effect_key: str) -> str:
    source_effect_key = source_effect_key.strip()
    if not source_effect_key:
        raise ValueError("source_effect_key is required")
    return f"{source_effect_key}::compensation"


def _canonical_compensation_key(source_effect_key: str, supplied: str | None) -> str:
    """Enforce one stable compensation identity per source Effect.

    Allowing callers to fork an ambiguous compensation under a second key would
    defeat idempotency and could issue the same cancellation twice. The optional
    argument is retained only for API compatibility and must equal the canonical key.
    """
    canonical = compensation_effect_key(source_effect_key)
    if supplied is not None and supplied != canonical:
        raise ValueError(
            f"compensation_key must equal canonical stable key {canonical!r}; key forking is forbidden"
        )
    return canonical


def _compensation_summary(compensation_effect: dict[str, Any]) -> dict[str, Any]:
    return {
        "compensation_effect_key": compensation_effect["effect_key"],
        "compensation_external_ref": compensation_effect.get("external_ref"),
        "result": compensation_effect.get("result"),
    }


def finalize_confirmed_compensation(
    *, store: Store, task_id: str, source_effect_key: str, compensation_effect_key_value: str
) -> dict[str, Any]:
    """Idempotently project a confirmed compensation Effect onto its source Effect."""
    compensation = store.get_effect(task_id, compensation_effect_key_value)
    if compensation["status"] != "COMPLETED":
        raise ValueError(
            f"compensation effect must be COMPLETED before source finalization, got {compensation['status']}"
        )
    source = store.get_effect(task_id, source_effect_key)
    summary = _compensation_summary(compensation)
    if source["status"] == "COMPENSATED":
        if source.get("compensation") != summary:
            raise ValueError("source effect already has a different compensation record")
        return source
    if source["status"] != "COMPLETED":
        raise ValueError(f"source effect cannot be compensated from {source['status']}")
    return store.compensate_effect(task_id, source_effect_key, summary)


async def shadow_execute_connector(
    *,
    store: Store,
    task_id: str,
    worker_id: str,
    lease_token: int,
    connector: EnterpriseConnector,
    operation: str,
    effect_key: str,
    payload: dict[str, Any],
) -> ShadowExecutionResult:
    """Evaluate an enterprise action without issuing the real mutation."""
    store.assert_lease(task_id, worker_id, lease_token)
    descriptor = require_operation(connector, operation)
    cap = descriptor.safety_for(operation)
    dry_run_performed = False
    evidence: dict[str, Any]
    if cap.supports_dry_run:
        result = await connector.dry_run(operation=operation, effect_key=effect_key, payload=payload)
        if result.outcome == ConnectorOutcome.COMPLETED:
            dry_run_performed = True
        evidence = {"dry_run_outcome": result.outcome.value, "data": result.data}
    else:
        evidence = {"dry_run_outcome": "NOT_SUPPORTED", "data": {"proposal_only": True}}

    store.assert_lease(task_id, worker_id, lease_token)
    store.event(
        task_id,
        "effect.shadow_evaluated",
        {
            "connector_id": descriptor.connector_id,
            "operation": operation,
            "effect_key": effect_key,
            "dry_run_performed": dry_run_performed,
            "evidence": evidence,
        },
    )
    return ShadowExecutionResult(
        connector_id=descriptor.connector_id,
        operation=operation,
        effect_key=effect_key,
        dry_run_performed=dry_run_performed,
        evidence=evidence,
    )


async def execute_live_connector_effect(
    *,
    store: Store,
    task_id: str,
    worker_id: str,
    lease_token: int,
    connector: EnterpriseConnector,
    operation: str,
    effect_key: str,
    payload: dict[str, Any],
) -> EffectExecutionResult:
    """Canonical live SPI execution path for a forward external mutation."""
    descriptor = require_operation(connector, operation)
    cap = descriptor.safety_for(operation)

    async def invoke(key: str) -> tuple[str, dict[str, Any]]:
        result = await connector.execute(operation=operation, effect_key=key, payload=payload)
        if result.outcome == ConnectorOutcome.REJECTED:
            raise DefinitiveNoEffect(
                str(result.data.get("code", "CONNECTOR_REJECTED")),
                str(result.data.get("reason", "connector rejected mutation and reports no effect")),
                dict(result.data),
            )
        if result.outcome != ConnectorOutcome.COMPLETED or not result.external_ref:
            raise RuntimeError(
                f"connector outcome is not a confirmed external effect: {result.outcome.value}"
            )
        return result.external_ref, result.data

    return await execute_effect(
        store=store,
        task_id=task_id,
        worker_id=worker_id,
        lease_token=lease_token,
        effect_key=effect_key,
        effect_type=operation,
        request=payload,
        invoke=invoke,
        downstream_retry_safe=cap.supports_stable_idempotency_key,
    )


async def execute_connector_compensation(
    *,
    store: Store,
    task_id: str,
    worker_id: str,
    lease_token: int,
    connector: EnterpriseConnector,
    operation: str,
    source_effect_key: str,
    reason: str,
    payload: dict[str, Any] | None = None,
    compensation_key: str | None = None,
) -> CompensationExecutionResult:
    """Execute compensation as a first-class side effect with its own crash window."""
    descriptor = require_operation(connector, operation)
    cap = descriptor.safety_for(operation)
    if not cap.supports_compensation:
        raise ConnectorContractError(f"operation {operation} does not support compensation")

    source = store.get_effect(task_id, source_effect_key)
    key = _canonical_compensation_key(source_effect_key, compensation_key)
    requested_payload = dict(payload or {})
    if source["status"] == "COMPENSATED":
        recorded = source.get("compensation") or {}
        recorded_key = recorded.get("compensation_effect_key")
        if not recorded_key:
            raise ValueError("compensated source effect is missing compensation Effect evidence")
        if key != recorded_key:
            raise ValueError("source effect was compensated with a different compensation key")
        child = store.get_effect(task_id, recorded_key)
        expected_request = {
            "source_effect_key": source_effect_key,
            "source_external_ref": source.get("external_ref"),
            "reason": reason,
            "payload": requested_payload,
        }
        if child.get("request") != expected_request:
            raise ValueError("compensation replay intent differs from the recorded compensation request")
        return CompensationExecutionResult(source, child, replayed=True, external_call_performed=False)
    if source["status"] != "COMPLETED" or not source.get("external_ref"):
        raise ValueError(
            "compensation requires a COMPLETED source effect with a confirmed external_ref"
        )

    request = {
        "source_effect_key": source_effect_key,
        "source_external_ref": source["external_ref"],
        "reason": reason,
        "payload": requested_payload,
    }

    async def invoke(comp_key: str) -> tuple[str, dict[str, Any]]:
        result = await connector.compensate(
            operation=operation,
            effect_key=comp_key,
            external_ref=source["external_ref"],
            reason=reason,
            payload=payload,
        )
        if result.outcome == ConnectorOutcome.REJECTED:
            raise DefinitiveNoEffect(
                str(result.data.get("code", "COMPENSATION_REJECTED")),
                str(result.data.get("reason", "connector rejected compensation and reports no compensation effect")),
                dict(result.data),
            )
        if result.outcome != ConnectorOutcome.COMPLETED or not result.external_ref:
            raise RuntimeError(
                f"connector compensation is not confirmed: {result.outcome.value}"
            )
        return result.external_ref, result.data

    child_result = await execute_effect(
        store=store,
        task_id=task_id,
        worker_id=worker_id,
        lease_token=lease_token,
        effect_key=key,
        effect_type=f"{operation}.compensate",
        request=request,
        invoke=invoke,
        downstream_retry_safe=cap.compensation_supports_stable_idempotency_key,
    )
    # A crash here is safe: the child remains COMPLETED and a later replay can
    # finalize the source without calling the enterprise system again.
    store.assert_lease(task_id, worker_id, lease_token)
    source = finalize_confirmed_compensation(
        store=store,
        task_id=task_id,
        source_effect_key=source_effect_key,
        compensation_effect_key_value=key,
    )
    return CompensationExecutionResult(
        source_effect=source,
        compensation_effect=child_result.effect,
        replayed=child_result.replayed,
        external_call_performed=child_result.external_call_performed,
    )


async def reconcile_connector_effect(
    *,
    store: Store,
    task_id: str,
    connector: EnterpriseConnector,
    operation: str,
    effect_key: str,
) -> ConnectorReconciliationResult:
    """Reconcile a RESERVED forward Effect using its operation contract."""
    descriptor = require_operation(connector, operation)
    cap = operation_capabilities(connector, operation)
    if not cap.supports_lookup_by_effect_key:
        effect = store.get_effect(task_id, effect_key)
        decision = ReconciliationDecision(
            "MANUAL_REVIEW", "connector cannot look up the external effect by stable key", effect
        )
        intervention = require_manual_intervention(
            store=store,
            task_id=task_id,
            effect_key=effect_key,
            code="LOOKUP_UNAVAILABLE",
            summary="External mutation outcome is unknown and the connector has no lookup capability.",
            required_action="Check the enterprise system using operator-visible references/logs and resolve the effect explicitly.",
            known_facts={"local_effect_status": effect["status"], "operation": operation},
            unknown_facts=("whether the external mutation committed",),
            evidence={"connector_id": descriptor.connector_id, "operation": operation},
        )
        return ConnectorReconciliationResult(decision, intervention)

    decision = await reconcile_reserved_effect(
        store=store,
        task_id=task_id,
        effect_key=effect_key,
        lookup=lambda key: connector.lookup(operation=operation, effect_key=key),
        downstream_retry_safe=cap.supports_stable_idempotency_key,
        not_found_proves_no_effect=cap.not_found_proves_no_effect,
    )
    intervention = None
    if decision.outcome == "MANUAL_REVIEW" and decision.effect["status"] == "RESERVED":
        intervention = require_manual_intervention(
            store=store,
            task_id=task_id,
            effect_key=effect_key,
            code="EXTERNAL_OUTCOME_UNPROVEN",
            summary="Connector lookup could not prove a safe automatic recovery path.",
            required_action="Verify the external record and close the effect with trusted operator evidence.",
            known_facts={"local_effect_status": decision.effect["status"], "operation": operation},
            unknown_facts=("whether the external mutation committed",),
            evidence={
                "connector_id": descriptor.connector_id,
                "operation": operation,
                "safety": descriptor.to_contract_dict()["operation_contracts"][operation],
            },
        )
    return ConnectorReconciliationResult(decision, intervention)


def resolve_connector_compensation_manually(
    *,
    store: Store,
    task_id: str,
    operation: str,
    source_effect_key: str,
    authority: TrustedHumanAuthority,
    resolution: ManualResolution | str,
    evidence_ref: str,
    external_ref: str | None = None,
    note: str | None = None,
    compensation_key: str | None = None,
    intervention_id: str | None = None,
) -> ConnectorReconciliationResult:
    """Resolve an ambiguous compensation and safely project confirmed truth.

    A crash after the child is manually confirmed but before source projection is
    recoverable: replay observes the COMPLETED child and only finalizes the source.
    """
    key = _canonical_compensation_key(source_effect_key, compensation_key)
    child = store.get_effect(task_id, key)
    expected_type = f"{operation}.compensate"
    if child["effect_type"] != expected_type:
        raise ValueError(
            f"compensation effect type mismatch: expected {expected_type}, got {child['effect_type']}"
        )
    request = child.get("request") or {}
    if request.get("source_effect_key") != source_effect_key:
        raise ValueError("compensation effect is not linked to the requested source effect")

    if child["status"] == "COMPLETED":
        source = finalize_confirmed_compensation(
            store=store,
            task_id=task_id,
            source_effect_key=source_effect_key,
            compensation_effect_key_value=key,
        )
        return ConnectorReconciliationResult(
            ReconciliationDecision(
                "CONFIRMED",
                "manually confirmed compensation was already completed; source projection recovered",
                source,
            )
        )

    resolved = resolve_reserved_effect_manually(
        store=store,
        task_id=task_id,
        effect_key=key,
        authority=authority,
        resolution=resolution,
        evidence_ref=evidence_ref,
        external_ref=external_ref,
        note=note,
        intervention_id=intervention_id,
    )
    normalized = ManualResolution(resolution)
    if normalized == ManualResolution.EXTERNAL_EFFECT_FOUND:
        source = finalize_confirmed_compensation(
            store=store,
            task_id=task_id,
            source_effect_key=source_effect_key,
            compensation_effect_key_value=key,
        )
        return ConnectorReconciliationResult(
            ReconciliationDecision(
                "CONFIRMED", "trusted human evidence confirms compensation", source
            )
        )
    return ConnectorReconciliationResult(
        ReconciliationDecision(
            "MANUAL_REVIEW",
            f"manual compensation resolution closed child as {resolved['status']} without proving compensation",
            resolved,
        )
    )


async def reconcile_connector_compensation(
    *,
    store: Store,
    task_id: str,
    connector: EnterpriseConnector,
    operation: str,
    source_effect_key: str,
    compensation_key: str | None = None,
) -> ConnectorReconciliationResult:
    """Reconcile the compensation Effect without assuming forward-call guarantees."""
    descriptor = require_operation(connector, operation)
    cap = descriptor.safety_for(operation)
    if not cap.supports_compensation:
        raise ConnectorContractError(f"operation {operation} does not support compensation")
    key = _canonical_compensation_key(source_effect_key, compensation_key)
    child = store.get_effect(task_id, key)
    if child["status"] == "COMPLETED":
        source = finalize_confirmed_compensation(
            store=store,
            task_id=task_id,
            source_effect_key=source_effect_key,
            compensation_effect_key_value=key,
        )
        return ConnectorReconciliationResult(
            ReconciliationDecision("CONFIRMED", "compensation already completed locally", source)
        )
    if child["status"] != "RESERVED":
        return ConnectorReconciliationResult(
            ReconciliationDecision(
                "MANUAL_REVIEW",
                f"compensation effect status {child['status']} is not automatically reconcilable",
                child,
            )
        )

    if not cap.compensation_supports_lookup_by_effect_key:
        decision = ReconciliationDecision(
            "MANUAL_REVIEW", "connector cannot look up compensation by stable key", child
        )
        intervention = require_manual_intervention(
            store=store,
            task_id=task_id,
            effect_key=key,
            code="COMPENSATION_LOOKUP_UNAVAILABLE",
            summary="Compensation outcome is unknown and cannot be looked up automatically.",
            required_action="Verify the compensation/cancel operation in the enterprise system and resolve this compensation Effect explicitly.",
            known_facts={"source_effect_key": source_effect_key, "operation": operation},
            unknown_facts=("whether compensation committed",),
            evidence={"connector_id": descriptor.connector_id, "operation": operation},
        )
        return ConnectorReconciliationResult(decision, intervention)

    decision = await reconcile_reserved_effect(
        store=store,
        task_id=task_id,
        effect_key=key,
        lookup=lambda comp_key: connector.lookup_compensation(operation=operation, effect_key=comp_key),
        downstream_retry_safe=cap.compensation_supports_stable_idempotency_key,
        not_found_proves_no_effect=cap.compensation_not_found_proves_no_effect,
    )
    if decision.outcome == "CONFIRMED":
        source = finalize_confirmed_compensation(
            store=store,
            task_id=task_id,
            source_effect_key=source_effect_key,
            compensation_effect_key_value=key,
        )
        decision = ReconciliationDecision(
            "CONFIRMED", "external system confirms the compensation side effect", source
        )
        return ConnectorReconciliationResult(decision)
    if decision.outcome == "MANUAL_REVIEW":
        intervention = require_manual_intervention(
            store=store,
            task_id=task_id,
            effect_key=key,
            code="COMPENSATION_OUTCOME_UNPROVEN",
            summary="Compensation lookup could not prove a safe automatic recovery path.",
            required_action="Verify the compensation record and resolve the compensation Effect with trusted operator evidence.",
            known_facts={"source_effect_key": source_effect_key, "operation": operation},
            unknown_facts=("whether compensation committed",),
            evidence={
                "connector_id": descriptor.connector_id,
                "operation": operation,
                "compensation_safety": {
                    "stable_idempotency": cap.compensation_supports_stable_idempotency_key,
                    "lookup": cap.compensation_supports_lookup_by_effect_key,
                    "not_found_proves_no_effect": cap.compensation_not_found_proves_no_effect,
                },
            },
        )
        return ConnectorReconciliationResult(decision, intervention)
    return ConnectorReconciliationResult(decision)

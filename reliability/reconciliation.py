# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from hosted.store import Store
from connectors.contracts import ReconciliationResult, ReconciliationStatus


@dataclass(frozen=True)
class ReconciliationDecision:
    outcome: str  # CONFIRMED | RETRY_ALLOWED | MANUAL_REVIEW
    reason: str
    effect: dict[str, Any]


async def reconcile_reserved_effect(
    *,
    store: Store,
    task_id: str,
    effect_key: str,
    lookup: Callable[[str], Awaitable[ReconciliationResult]],
    downstream_retry_safe: bool,
    not_found_proves_no_effect: bool = False,
) -> ReconciliationDecision:
    """Resolve the crash window between remote mutation and local completion.

    FOUND -> complete local ledger from external truth.
    NOT_FOUND -> retry only if same-key retry is deduplicated OR the connector
    explicitly guarantees that NOT_FOUND proves the original mutation did not
    happen and cannot later commit.
    UNKNOWN -> fail closed for human/manual reconciliation.
    """
    effect = store.get_effect(task_id, effect_key)
    if effect["status"] == "COMPLETED":
        return ReconciliationDecision("CONFIRMED", "effect already completed locally", effect)
    if effect["status"] != "RESERVED":
        return ReconciliationDecision(
            "MANUAL_REVIEW",
            f"effect status {effect['status']} is not automatically reconcilable",
            effect,
        )

    result = await lookup(effect_key)
    if result.status == ReconciliationStatus.FOUND and result.external_ref:
        completed = store.complete_effect(
            task_id, effect_key, external_ref=result.external_ref, result=result.data
        )
        store.event(
            task_id,
            "effect.reconciled",
            {"effect_key": effect_key, "outcome": "FOUND", "external_ref": result.external_ref},
        )
        return ReconciliationDecision(
            "CONFIRMED", "external system confirms the side effect", completed
        )

    retry_allowed = (
        result.status == ReconciliationStatus.NOT_FOUND
        and (downstream_retry_safe or not_found_proves_no_effect)
    )
    if retry_allowed:
        store.event(
            task_id,
            "effect.reconciliation_retry_allowed",
            {
                "effect_key": effect_key,
                "outcome": "NOT_FOUND",
                "stable_key_retry_safe": downstream_retry_safe,
                "not_found_proves_no_effect": not_found_proves_no_effect,
            },
        )
        reason = (
            "stable-key retry is deduplicated"
            if downstream_retry_safe
            else "connector guarantees NOT_FOUND proves no effect"
        )
        return ReconciliationDecision("RETRY_ALLOWED", reason, effect)

    store.event(
        task_id,
        "effect.reconciliation_manual",
        {
            "effect_key": effect_key,
            "outcome": result.status.value,
            "retry_safe": downstream_retry_safe,
            "not_found_proves_no_effect": not_found_proves_no_effect,
        },
    )
    return ReconciliationDecision(
        "MANUAL_REVIEW", "external outcome cannot be proven safe for automatic replay", effect
    )

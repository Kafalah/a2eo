# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from hosted.store import LeaseLost, Store


class AmbiguousSideEffect(RuntimeError):
    """The local ledger cannot prove whether an external side effect happened."""


class CompensationFailed(RuntimeError):
    pass


class DefinitiveNoEffect(RuntimeError):
    """Connector proves the requested mutation did not occur.

    This is intentionally distinct from transport exceptions/timeouts, whose
    remote outcome is unknown and must remain RESERVED.
    """

    def __init__(self, code: str, reason: str, detail: dict[str, Any] | None = None):
        super().__init__(f"{code}: {reason}")
        self.code = code
        self.reason = reason
        self.detail = detail or {}


@dataclass(frozen=True)
class EffectExecutionResult:
    effect: dict[str, Any]
    replayed: bool
    external_call_performed: bool


async def execute_effect(
    *,
    store: Store,
    task_id: str,
    worker_id: str,
    lease_token: int,
    effect_key: str,
    effect_type: str,
    request: dict[str, Any],
    invoke: Callable[[str], Awaitable[tuple[str, dict[str, Any]]]],
    downstream_retry_safe: bool,
    execution_context: dict[str, Any] | None = None,
) -> EffectExecutionResult:
    """Execute one external side effect with fencing + durable idempotency intent.

    `invoke` receives the stable effect_key and MUST forward it to a downstream
    idempotency mechanism when `downstream_retry_safe=True`.

    If an existing effect is only RESERVED, local state is ambiguous: a previous
    process may have executed the remote action and crashed before recording the
    result. We therefore refuse automatic replay unless the downstream is known
    to deduplicate the same stable key.
    """
    store.assert_lease(task_id, worker_id, lease_token)
    effect, replayed = store.reserve_effect(task_id, effect_key, effect_type, request, execution_context)

    if replayed and effect["status"] == "COMPLETED":
        return EffectExecutionResult(effect=effect, replayed=True, external_call_performed=False)
    if replayed and effect["status"] == "COMPENSATED":
        raise AmbiguousSideEffect(f"effect {effect_key} was already compensated")
    if replayed and effect["status"] == "FAILED":
        raise AmbiguousSideEffect(f"effect {effect_key} previously failed; explicit recovery decision required")
    if replayed and effect["status"] == "UNRESOLVED":
        raise AmbiguousSideEffect(
            f"effect {effect_key} is UNRESOLVED; external outcome remains unknown and cannot be replayed"
        )
    if replayed and effect["status"] == "RESERVED" and not downstream_retry_safe:
        store.event(task_id, "effect.ambiguous", {
            "effect_key": effect_key,
            "effect_type": effect_type,
            "reason": "reserved_without_confirmed_result_and_downstream_not_retry_safe",
        })
        raise AmbiguousSideEffect(
            f"effect {effect_key} is RESERVED with unknown remote outcome; downstream replay safety is not proven"
        )

    # Re-check after reserve: ownership could have changed while waiting on DB lock.
    store.assert_lease(task_id, worker_id, lease_token)
    try:
        external_ref, result = await invoke(effect_key)
    except DefinitiveNoEffect as exc:
        # A connector may return a deterministic rejection only when it can prove
        # the mutation did not occur. The worker must still own a live lease before
        # writing that terminal fact; otherwise a stale worker could overwrite the
        # recovery owner after a slow remote call.
        store.assert_lease(task_id, worker_id, lease_token)
        failed = store.fail_effect(task_id, effect_key, {
            "code": exc.code,
            "reason": exc.reason,
            "detail": exc.detail,
        })
        store.event(task_id, "effect.invoke_rejected", {
            "effect_key": effect_key,
            "effect_type": effect_type,
            "code": exc.code,
            "reason": exc.reason,
        })
        raise
    except Exception as exc:
        # A failed network call does not prove the remote side effect did not occur.
        # Keep RESERVED to represent uncertainty rather than incorrectly marking FAILED.
        store.event(task_id, "effect.invoke_unknown", {
            "effect_key": effect_key,
            "effect_type": effect_type,
            "error": repr(exc),
            "downstream_retry_safe": downstream_retry_safe,
        })
        raise

    # If lease was lost after remote execution, DO NOT let the stale worker finalize.
    # The new worker will see RESERVED and apply the ambiguity rule above.
    store.assert_lease(task_id, worker_id, lease_token)
    completed = store.complete_effect(task_id, effect_key, external_ref=external_ref, result=result)
    return EffectExecutionResult(effect=completed, replayed=replayed, external_call_performed=True)


async def compensate_completed_effects(
    *,
    store: Store,
    task_id: str,
    handlers: dict[str, Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]],
) -> list[dict[str, Any]]:
    """Legacy local-handler Saga helper for deterministic/in-process compensation.

    IMPORTANT: this helper does not provide a durable crash window around the
    handler itself. It MUST NOT be used for real external ERP/WMS/TMS mutations.
    External compensation belongs in `execute_connector_compensation()`, where
    compensation is represented as its own RESERVED/COMPLETED Effect.
    """
    effects = list(reversed(store.list_effects(task_id)))
    out: list[dict[str, Any]] = []
    for effect in effects:
        if effect["status"] == "COMPENSATED":
            out.append(effect)
            continue
        if effect["status"] != "COMPLETED":
            continue
        handler = handlers.get(effect["effect_type"])
        if handler is None:
            store.event(task_id, "effect.compensation_blocked", {
                "effect_key": effect["effect_key"], "effect_type": effect["effect_type"], "reason": "handler_missing"
            })
            raise CompensationFailed(f"missing compensation handler for {effect['effect_type']}")
        try:
            compensation = await handler(effect)
        except Exception as exc:
            store.event(task_id, "effect.compensation_failed", {
                "effect_key": effect["effect_key"], "effect_type": effect["effect_type"], "error": repr(exc)
            })
            raise CompensationFailed(f"compensation failed for {effect['effect_key']}") from exc
        out.append(store.compensate_effect(task_id, effect["effect_key"], compensation))
    return out

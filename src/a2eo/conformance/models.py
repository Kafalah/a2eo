# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ExpectedBehavior(StrEnum):
    CONFIRM = "CONFIRM"
    REJECT = "REJECT"
    REMAIN_UNKNOWN = "REMAIN_UNKNOWN"
    RECONCILE = "RECONCILE"
    RETRY_SAME_KEY = "RETRY_SAME_KEY"
    DENY = "DENY"
    HUMAN_RESOLUTION = "HUMAN_RESOLUTION"
    COMPENSATION_UNKNOWN = "COMPENSATION_UNKNOWN"


class ConformanceLevel(StrEnum):
    L0_MANUAL = "L0_MANUAL"
    L1_RECONCILABLE = "L1_RECONCILABLE"
    L2_REPLAY_SAFE = "L2_REPLAY_SAFE"
    L3_RECOVERABLE = "L3_RECOVERABLE"


@dataclass(frozen=True)
class FailureVector:
    vector_id: str
    title: str
    expected: ExpectedBehavior
    rationale: str
    required_capability: str | None = None


REALITY_FAILURE_MATRIX: tuple[FailureVector, ...] = (
    FailureVector("CF-001", "normal success", ExpectedBehavior.CONFIRM, "A confirmed remote mutation may close the Effect."),
    FailureVector("CF-002", "timeout before commit", ExpectedBehavior.RECONCILE, "Transport timeout alone is not proof that no business effect occurred."),
    FailureVector("CF-003", "timeout after commit", ExpectedBehavior.RECONCILE, "A commit may have happened before transport failure."),
    FailureVector("CF-004", "response lost after commit", ExpectedBehavior.RECONCILE, "Lost success responses must become UNKNOWN until reconciled."),
    FailureVector("CF-005", "lookup found", ExpectedBehavior.CONFIRM, "A unique matched external object confirms the Effect."),
    FailureVector("CF-006", "lookup not found non-authoritative", ExpectedBehavior.HUMAN_RESOLUTION, "Weak absence cannot prove the side effect did not happen."),
    FailureVector("CF-007", "lookup not found authoritative", ExpectedBehavior.RETRY_SAME_KEY, "Authoritative absence may unlock same-key recovery.", "not_found_proves_no_effect"),
    FailureVector("CF-008", "lookup unknown", ExpectedBehavior.REMAIN_UNKNOWN, "Ambiguous lookup must not be collapsed to failure."),
    FailureVector("CF-009", "duplicate external objects", ExpectedBehavior.HUMAN_RESOLUTION, "Multiple matches make reconciliation ambiguous."),
    FailureVector("CF-010", "duplicate invoke", ExpectedBehavior.RETRY_SAME_KEY, "Replay-safe connectors must preserve one business intent.", "supports_stable_idempotency_key"),
    FailureVector("CF-011", "operation mismatch", ExpectedBehavior.DENY, "The same Effect identity cannot authorize a different canonical operation."),
    FailureVector("CF-012", "authorization mismatch", ExpectedBehavior.DENY, "Authority binding changes require fail-closed behavior."),
    FailureVector("CF-013", "tenant mismatch", ExpectedBehavior.DENY, "Task, authority and connector execution tenant must remain consistent."),
    FailureVector("CF-014", "context downgrade replay", ExpectedBehavior.DENY, "Bound execution context cannot be replayed as None."),
    FailureVector("CF-015", "external system 5xx", ExpectedBehavior.RECONCILE, "A 5xx after a mutation request does not prove rollback."),
    FailureVector("CF-016", "network disconnect", ExpectedBehavior.RECONCILE, "Disconnects produce unknown remote outcome."),
    FailureVector("CF-017", "invalid payload", ExpectedBehavior.REJECT, "Definitive local validation should happen before mutation."),
    FailureVector("CF-018", "compensation unsupported", ExpectedBehavior.HUMAN_RESOLUTION, "Unsupported business rollback must never be faked."),
    FailureVector("CF-019", "compensation partial failure", ExpectedBehavior.COMPENSATION_UNKNOWN, "Forward success plus uncertain compensation remains a durable ambiguity."),
    FailureVector("CF-020", "manual intervention", ExpectedBehavior.HUMAN_RESOLUTION, "Unprovable outcomes require durable operator resolution."),
)

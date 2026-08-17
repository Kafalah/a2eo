# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from hosted.store import Store


MANUAL_EFFECT_RESOLUTION_ACTION = "resolve_ambiguous_external_effect"


class ManualResolution(StrEnum):
    EXTERNAL_EFFECT_FOUND = "EXTERNAL_EFFECT_FOUND"
    EXTERNAL_EFFECT_NOT_FOUND_ABORT = "EXTERNAL_EFFECT_NOT_FOUND_ABORT"
    ABORT_UNRESOLVED = "ABORT_UNRESOLVED"


DEFAULT_ALLOWED_RESOLUTIONS = tuple(x.value for x in ManualResolution)


@dataclass(frozen=True)
class TrustedHumanAuthority:
    """Authentication/authorization result supplied by a trusted control plane."""

    authenticated_operator_id: str
    tenant_id: str
    allowed_actions: frozenset[str]
    authn_context: str

    def validate_for(self, *, tenant_id: str, action: str) -> None:
        if not self.authenticated_operator_id.strip():
            raise PermissionError("authenticated_operator_id is required")
        if not self.tenant_id.strip() or self.tenant_id != tenant_id:
            raise PermissionError("human authority tenant does not match task tenant")
        if action not in self.allowed_actions:
            raise PermissionError(f"human authority does not allow {action}")
        if not self.authn_context.strip():
            raise PermissionError("authn_context is required for manual resolution evidence")


@dataclass(frozen=True)
class ManualIntervention:
    intervention_id: str
    status: str
    code: str
    summary: str
    required_action: str
    prohibited_automatic_action: str
    allowed_resolutions: tuple[str, ...]
    known_facts: dict[str, Any]
    unknown_facts: tuple[str, ...]
    evidence: dict[str, Any]


def _from_row(row: dict[str, Any]) -> ManualIntervention:
    return ManualIntervention(
        intervention_id=row["intervention_id"],
        status=row["status"],
        code=row["code"],
        summary=row["summary"],
        required_action=row["required_action"],
        prohibited_automatic_action=row["prohibited_automatic_action"],
        allowed_resolutions=tuple(row["allowed_resolutions"]),
        known_facts=dict(row["known_facts"]),
        unknown_facts=tuple(row["unknown_facts"]),
        evidence=dict(row["evidence"]),
    )


def require_manual_intervention(
    *,
    store: Store,
    task_id: str,
    effect_key: str,
    code: str,
    summary: str,
    required_action: str,
    evidence: dict[str, Any] | None = None,
    known_facts: dict[str, Any] | None = None,
    unknown_facts: list[str] | tuple[str, ...] | None = None,
    allowed_resolutions: tuple[str, ...] = DEFAULT_ALLOWED_RESOLUTIONS,
) -> ManualIntervention:
    """Open an idempotent, durable exceptional-resolution record."""
    row, _replayed = store.open_manual_intervention(
        task_id=task_id,
        effect_key=effect_key,
        code=code,
        summary=summary,
        required_action=required_action,
        prohibited_automatic_action="DO_NOT_RETRY_OR_COMPENSATE_UNTIL_RESOLVED",
        allowed_resolutions=list(allowed_resolutions),
        known_facts=known_facts or {},
        unknown_facts=list(unknown_facts or ("external_outcome",)),
        evidence=evidence or {},
    )
    return _from_row(row)


def resolve_reserved_effect_manually(
    *,
    store: Store,
    task_id: str,
    effect_key: str,
    authority: TrustedHumanAuthority,
    resolution: ManualResolution | str,
    evidence_ref: str,
    external_ref: str | None = None,
    note: str | None = None,
    intervention_id: str | None = None,
) -> dict[str, Any]:
    """Resolve an OPEN manual intervention using trusted human authority.

    `ABORT_UNRESOLVED` preserves unknown truth as Effect status `UNRESOLVED`.
    It never rewrites uncertainty into `FAILED` merely to close the workflow.
    """
    if not isinstance(authority, TrustedHumanAuthority):
        raise PermissionError("manual resolution requires TrustedHumanAuthority")
    task = store.get_task(task_id)
    authority.validate_for(tenant_id=task["tenant_id"], action=MANUAL_EFFECT_RESOLUTION_ACTION)

    evidence_ref = evidence_ref.strip()
    if not evidence_ref:
        raise ValueError("evidence_ref is required")
    resolution = ManualResolution(resolution)
    if resolution == ManualResolution.EXTERNAL_EFFECT_FOUND:
        if not external_ref or not external_ref.strip():
            raise ValueError("external_ref is required when external effect is found")
        external_ref = external_ref.strip()

    open_intervention = store.get_open_manual_intervention(task_id, effect_key)
    if open_intervention is None:
        raise ValueError("manual resolution requires an OPEN intervention for this effect")
    if intervention_id is not None and intervention_id != open_intervention["intervention_id"]:
        raise ValueError("intervention_id does not match the OPEN intervention")

    detail = {
        "operator_id": authority.authenticated_operator_id,
        "tenant_id": authority.tenant_id,
        "authn_context": authority.authn_context,
        "resolution": resolution.value,
        "evidence_ref": evidence_ref,
        "note": note,
    }
    if external_ref is not None:
        # Keep the operator-observed external reference in the intervention and
        # audit evidence, not only on the Effect row.
        detail["external_ref"] = external_ref
    return store.resolve_manual_intervention_effect(
        task_id=task_id,
        effect_key=effect_key,
        intervention_id=open_intervention["intervention_id"],
        resolution=resolution.value,
        detail=detail,
        external_ref=external_ref,
    )

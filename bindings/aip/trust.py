# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
from typing import Any, Mapping

from governance.delegation import DelegationDecision, authorize_delegation_ref
from governance.operation import CanonicalOperation


class AIPTrustBindingError(RuntimeError):
    """A verified AIP trust context cannot be safely projected into A2EO."""


TRUSTED_ACS_SOURCES = frozenset({"registry", "discovery"})
SUPPORTED_AIP_PROTOCOL_VERSIONS = frozenset({"02.01", "v02.01"})
SUPPORTED_CHANNELS = frozenset({"direct-rpc", "group", "hybrid", "mq-inbox"})
A2EO_EXPERIMENTAL_CAI_URI_SCHEME = "a2eo-cai"


def _non_empty(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AIPTrustBindingError(f"{name} must be a non-empty string")
    return value.strip()


def _normalized_protocol_version(value: str) -> str:
    text = _non_empty(value, "protocol_version")
    if text not in SUPPORTED_AIP_PROTOCOL_VERSIONS:
        raise AIPTrustBindingError(
            f"unsupported AIP protocol version {text!r}; v0.4.5 binds the ACPs-spec-AIP-v02.01 interaction surface"
        )
    return "02.01"


def _canonical_hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class TrustedACS:
    """Security-relevant projection of an AIP Agent Card (ACS).

    ACS remains descriptive metadata, never enterprise authority. A2EO accepts it
    as trusted identity metadata only after it came through Registry/Discovery.
    """

    aic: str
    active: bool
    protocol_version: str
    source: str
    name: str | None = None
    entity_user_id: str | None = None
    security_schemes: frozenset[str] = field(default_factory=frozenset)
    skill_ids: tuple[str, ...] = ()

    @classmethod
    def from_document(cls, document: Mapping[str, Any], *, source: str) -> "TrustedACS":
        if source not in TRUSTED_ACS_SOURCES:
            raise AIPTrustBindingError(
                "ACS trust source must be AIP registry/discovery; direct well-known metadata is advisory only"
            )
        aic = _non_empty(document.get("aic"), "acs.aic")
        active = document.get("active")
        if not isinstance(active, bool):
            raise AIPTrustBindingError("acs.active must be boolean")
        protocol_version = _normalized_protocol_version(str(document.get("protocolVersion", "")))
        raw_security = document.get("securitySchemes") or {}
        if not isinstance(raw_security, Mapping):
            raise AIPTrustBindingError("acs.securitySchemes must be an object when present")
        skills: list[str] = []
        raw_skills = document.get("skills") or []
        if isinstance(raw_skills, list):
            for skill in raw_skills:
                if isinstance(skill, Mapping):
                    candidate = skill.get("id") or skill.get("name")
                    if isinstance(candidate, str) and candidate.strip():
                        skills.append(candidate.strip())
        name = document.get("name")
        entity_user_id = document.get("entityUserId")
        return cls(
            aic=aic, active=active, protocol_version=protocol_version, source=source,
            name=name.strip() if isinstance(name, str) and name.strip() else None,
            entity_user_id=entity_user_id.strip() if isinstance(entity_user_id, str) and entity_user_id.strip() else None,
            security_schemes=frozenset(str(k) for k in raw_security.keys()), skill_ids=tuple(skills),
        )

    def validate_for(self, authenticated_aic: str) -> None:
        if self.source not in TRUSTED_ACS_SOURCES:
            raise AIPTrustBindingError("ACS is not from a trusted AIP registry/discovery source")
        if not self.active:
            raise AIPTrustBindingError("AIP ACS is inactive; fail closed")
        if self.aic != authenticated_aic:
            raise AIPTrustBindingError("AIP ACS AIC does not match the authenticated AIC")
        _normalized_protocol_version(self.protocol_version)

    def audit_projection(self) -> dict[str, Any]:
        return {
            "aic": self.aic, "active": self.active,
            "protocol_version": _normalized_protocol_version(self.protocol_version),
            "source": self.source, "name": self.name, "entity_user_id": self.entity_user_id,
            "security_schemes": sorted(self.security_schemes),
            "skill_ids_advisory": list(self.skill_ids),
        }


@dataclass(frozen=True)
class AIPTrustContext:
    """Verified AIP identity/trust evidence consumed by A2EO.

    A2EO consumes an upstream verification result; it does not issue AIC/CAI,
    operate a CA, or turn ACS skills into enterprise permissions.
    """

    authenticated_aic: str
    message_sender_id: str
    identity_verified: bool
    authentication_method: str
    protocol_version: str = "02.01"
    acps_release: str = "2.1.0"
    channel: str = "direct-rpc"
    cai_uri: str | None = None
    transport_security: str | None = None
    acs: TrustedACS | None = None

    def validate(self) -> "AIPTrustContext":
        aic = _non_empty(self.authenticated_aic, "authenticated_aic")
        sender = _non_empty(self.message_sender_id, "message_sender_id")
        if not self.identity_verified:
            raise AIPTrustBindingError("AIP transport identity is not verified; fail closed")
        _non_empty(self.authentication_method, "authentication_method")
        _normalized_protocol_version(self.protocol_version)
        if self.acps_release != "2.1.0":
            raise AIPTrustBindingError(
                f"unsupported ACPs release mapping {self.acps_release!r}; v0.4.5 trust mapping is pinned to 2.1.0"
            )
        if self.channel not in SUPPORTED_CHANNELS:
            raise AIPTrustBindingError(f"unsupported AIP channel: {self.channel!r}")
        if aic != sender:
            raise AIPTrustBindingError("AIP senderId does not match the authenticated AIC; fail closed")
        if self.cai_uri is not None:
            expected = f"{A2EO_EXPERIMENTAL_CAI_URI_SCHEME}://{aic}"
            if self.cai_uri != expected:
                raise AIPTrustBindingError(
                    "experimental A2EO CAI reference URI identity mismatch; "
                    "this URI is not an ACPs-standardized CAI URI"
                )
        if self.acs is not None:
            self.acs.validate_for(aic)
        return self

    def delegation_subject(self) -> str:
        self.validate(); return self.authenticated_aic.strip()

    def principal(self) -> dict[str, Any]:
        self.validate()
        return {"principal_type": "AIP_AGENT", "principal_id": self.authenticated_aic.strip(),
                "protocol": "AIP", "protocol_version": "02.01", "acps_release": self.acps_release,
                "channel": self.channel}

    def audit_metadata(self) -> dict[str, Any]:
        self.validate()
        data: dict[str, Any] = {**self.principal(), "identity_verified": True,
            "authentication_method": self.authentication_method,
            "cai_uri": self.cai_uri,
            "cai_uri_semantics": "a2eo-experimental-reference-not-acps-standard",
            "transport_security": self.transport_security}
        if self.acs is not None:
            data["acs"] = self.acs.audit_projection()
        return data


@dataclass(frozen=True)
class AIPEnterpriseAuthorityContext:
    """Verified AIP trust projected onto one immutable Canonical Operation."""

    trust: AIPTrustContext
    operation: CanonicalOperation
    delegation_ref: str
    delegation_tenant_id: str | None
    issuer_principal: str | None
    decision: DelegationDecision

    @property
    def tenant_id(self) -> str:
        return self.operation.tenant_id

    @property
    def action(self) -> str:
        return self.operation.action

    @property
    def resource_id(self) -> str:
        return self.operation.resource_id

    def evidence(self) -> dict[str, Any]:
        trust = self.trust.audit_metadata()
        op = self.operation.document()
        data = {
            "schema": "a2eo.aip-enterprise-authority.v0.4.5",
            "trust": trust,
            "canonical_operation": {**op, "operation_hash": self.operation.digest()},
            "delegation": {
                "delegation_ref": self.delegation_ref,
                "tenant_id": self.delegation_tenant_id,
                "issuer_principal": self.issuer_principal,
                "delegate_agent_id": self.trust.delegation_subject(),
                "authority_source": "a2eo-server-side-delegation",
            },
            "authorization": {
                "tenant_id": self.operation.tenant_id,
                "action": self.operation.action,
                "resource_id": self.operation.resource_id,
                "amount": self.operation.amount,
                "currency": self.operation.currency,
                "canonical_operation_hash": self.operation.digest(),
                "allowed": self.decision.allowed,
                "code": self.decision.code,
                "reason": self.decision.reason,
                "capability_is_authority": False,
            },
        }
        data["evidence_hash"] = _canonical_hash(data)
        return data


def bind_aip_enterprise_authority(
    store: Any, *, delegation_ref: str, trust_context: AIPTrustContext, operation: CanonicalOperation,
) -> AIPEnterpriseAuthorityContext:
    """Bind AIP identity and server-side delegation to the exact operation to execute.

    Security invariants:
    - Task tenant == Canonical Operation/Authority tenant (enforced while building operation)
    - Delegation tenant == Authority tenant
    - Authorization dimensions and the exact Connector payload share one operation hash
    """
    subject = trust_context.delegation_subject()
    issuer = None
    delegation_tenant = None
    try:
        grant = store.get_delegation(delegation_ref)
        delegation_tenant = grant.get("tenant_id")
        issuer = grant.get("issuer_principal")
        if delegation_tenant != operation.tenant_id:
            decision = DelegationDecision(
                False, "DELEGATION_TENANT_MISMATCH",
                "delegation tenant does not match task/authority tenant",
            )
        else:
            decision = authorize_delegation_ref(
                store, delegation_ref=delegation_ref, tenant_id=operation.tenant_id,
                delegate_agent_id=subject, action=operation.action, resource_id=operation.resource_id,
                amount=operation.amount, currency=operation.currency,
            )
    except KeyError:
        decision = DelegationDecision(False, "DELEGATION_NOT_FOUND", "trusted delegation reference was not found")

    return AIPEnterpriseAuthorityContext(
        trust=trust_context, operation=operation, delegation_ref=delegation_ref,
        delegation_tenant_id=delegation_tenant, issuer_principal=issuer, decision=decision,
    )


def authorize_aip_trust_context(store: Any, **kwargs: Any) -> DelegationDecision:
    """Compatibility helper for pre-v0.4.5 decision-only callers.

    It does not execute an Effect and therefore cannot provide Canonical Operation
    binding. New execution code MUST use ``bind_aip_enterprise_authority`` with a
    ``CanonicalOperation``.
    """
    trust_context = kwargs.pop("trust_context")
    subject = trust_context.delegation_subject()
    return authorize_delegation_ref(store, delegate_agent_id=subject, **kwargs)

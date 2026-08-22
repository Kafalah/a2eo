# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from governance.delegation import DelegationDecision, authorize_delegation_ref


class AIPTrustBindingError(RuntimeError):
    """A verified AIP trust context cannot be safely projected into A2EO."""


TRUSTED_ACS_SOURCES = frozenset({"registry", "discovery"})
SUPPORTED_AIP_PROTOCOL_VERSIONS = frozenset({"02.01", "v02.01"})
SUPPORTED_CHANNELS = frozenset({"direct-rpc", "group", "hybrid", "mq-inbox"})


def _non_empty(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AIPTrustBindingError(f"{name} must be a non-empty string")
    return value.strip()


def _normalized_protocol_version(value: str) -> str:
    text = _non_empty(value, "protocol_version")
    if text not in SUPPORTED_AIP_PROTOCOL_VERSIONS:
        raise AIPTrustBindingError(
            f"unsupported AIP protocol version {text!r}; v0.4.4 binds the ACPs-spec-AIP-v02.01 interaction surface"
        )
    return "02.01"


@dataclass(frozen=True)
class TrustedACS:
    """Security-relevant projection of an AIP Agent Card (ACS).

    The ACS is descriptive metadata, not authority.  A2EO only treats it as a
    trusted identity binding when it was obtained from an AIP registry/discovery
    path.  Direct ``/.well-known/agent-card.json`` retrieval is intentionally not
    accepted as a trusted source by default.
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
        if raw_security is not None and not isinstance(raw_security, Mapping):
            raise AIPTrustBindingError("acs.securitySchemes must be an object when present")
        security_schemes = frozenset(str(k) for k in raw_security.keys()) if raw_security else frozenset()

        skill_ids: list[str] = []
        raw_skills = document.get("skills") or []
        if isinstance(raw_skills, list):
            for skill in raw_skills:
                if isinstance(skill, Mapping):
                    candidate = skill.get("id") or skill.get("name")
                    if isinstance(candidate, str) and candidate.strip():
                        skill_ids.append(candidate.strip())

        name = document.get("name")
        entity_user_id = document.get("entityUserId")
        return cls(
            aic=aic,
            active=active,
            protocol_version=protocol_version,
            source=source,
            name=name.strip() if isinstance(name, str) and name.strip() else None,
            entity_user_id=entity_user_id.strip()
            if isinstance(entity_user_id, str) and entity_user_id.strip()
            else None,
            security_schemes=security_schemes,
            skill_ids=tuple(skill_ids),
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
        """Return non-secret ACS evidence safe for A2EO audit events."""
        return {
            "aic": self.aic,
            "active": self.active,
            "protocol_version": _normalized_protocol_version(self.protocol_version),
            "source": self.source,
            "name": self.name,
            "entity_user_id": self.entity_user_id,
            "security_schemes": sorted(self.security_schemes),
            # skills are evidence/descriptive metadata only; they never become authority.
            "skill_ids_advisory": list(self.skill_ids),
        }


@dataclass(frozen=True)
class AIPTrustContext:
    """Verified AIP identity/trust evidence consumed by A2EO.

    A2EO does *not* verify CAI certificates or operate the AIP identity registry.
    Those are upstream AIP responsibilities.  This object accepts the verified
    result of that layer, binds it to the message ``senderId`` and optional ACS,
    then exposes a stable A2EO principal for delegation, execution policy and
    audit.

    ``acps_release`` identifies the upstream ACPs ecosystem release used by this
    mapping.  ``protocol_version`` identifies the AIP interaction specification;
    they are deliberately separate because ACPs v2.1.0 still publishes the
    AIP interaction document as v02.01.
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
                f"unsupported ACPs release mapping {self.acps_release!r}; v0.4.4 trust mapping is pinned to 2.1.0"
            )
        if self.channel not in SUPPORTED_CHANNELS:
            raise AIPTrustBindingError(f"unsupported AIP channel: {self.channel!r}")
        if aic != sender:
            raise AIPTrustBindingError(
                "AIP senderId does not match the authenticated AIC; fail closed before delegation evaluation"
            )
        if self.cai_uri is not None:
            expected = f"acps://{aic}"
            if self.cai_uri != expected:
                raise AIPTrustBindingError(
                    f"CAI URI identity mismatch: expected {expected!r}, got {self.cai_uri!r}"
                )
        if self.acs is not None:
            self.acs.validate_for(aic)
        return self

    def delegation_subject(self) -> str:
        self.validate()
        return self.authenticated_aic.strip()

    def principal(self) -> dict[str, Any]:
        self.validate()
        return {
            "principal_type": "AIP_AGENT",
            "principal_id": self.authenticated_aic.strip(),
            "protocol": "AIP",
            "protocol_version": "02.01",
            "acps_release": self.acps_release,
            "channel": self.channel,
        }

    def audit_metadata(self) -> dict[str, Any]:
        """Return a credential-free trust record suitable for tamper-evident audit."""
        self.validate()
        data: dict[str, Any] = {
            **self.principal(),
            "identity_verified": True,
            "authentication_method": self.authentication_method,
            "cai_uri": self.cai_uri,
            "transport_security": self.transport_security,
        }
        if self.acs is not None:
            data["acs"] = self.acs.audit_projection()
        return data


def authorize_aip_trust_context(
    store: Any,
    *,
    delegation_ref: str,
    tenant_id: str,
    trust_context: AIPTrustContext,
    action: str,
    resource_id: str,
    amount: float | None = None,
    currency: str | None = None,
) -> DelegationDecision:
    """Resolve A2EO authority using a verified AIP principal plus trusted grant storage.

    ACS skills/capabilities are intentionally *not* converted into permission.
    The AIP context proves the subject; A2EO's server-side delegation grant proves
    whether this particular enterprise action is authorized.
    """
    subject = trust_context.delegation_subject()
    return authorize_delegation_ref(
        store,
        delegation_ref=delegation_ref,
        tenant_id=tenant_id,
        delegate_agent_id=subject,
        action=action,
        resource_id=resource_id,
        amount=amount,
        currency=currency,
    )

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from governance.delegation import DelegationDecision

from .trust import AIPTrustBindingError, AIPTrustContext, authorize_aip_trust_context


# Backward-compatible public exception name retained for v0.4.x callers.
AIPIdentityBindingError = AIPTrustBindingError


@dataclass(frozen=True)
class AIPIdentityContext:
    """Compatibility wrapper for the v0.4.3 verified-transport identity API.

    ``authenticated_aic`` must already be the output of a trusted AIP identity
    verification boundary.  New code SHOULD use :class:`AIPTrustContext` so the
    authentication method, optional A2EO experimental CAI reference URI, ACS provenance and AIP channel can be carried
    into audit and execution policy.
    """

    authenticated_aic: str
    message_sender_id: str

    def delegation_subject(self) -> str:
        return AIPTrustContext(
            authenticated_aic=self.authenticated_aic,
            message_sender_id=self.message_sender_id,
            identity_verified=True,
            authentication_method="legacy-verified-aip-transport",
        ).delegation_subject()


def authorize_aip_delegation_ref(
    store: Any,
    *,
    delegation_ref: str,
    tenant_id: str,
    authenticated_aic: str,
    message_sender_id: str,
    action: str,
    resource_id: str,
    amount: float | None = None,
    currency: str | None = None,
) -> DelegationDecision:
    """Backward-compatible v0.4.3 helper.

    It deliberately assumes ``authenticated_aic`` has already been verified by
    the AIP transport/identity layer, exactly as the v0.4.3 API required.
    """
    context = AIPTrustContext(
        authenticated_aic=authenticated_aic,
        message_sender_id=message_sender_id,
        identity_verified=True,
        authentication_method="legacy-verified-aip-transport",
    )
    return authorize_aip_trust_context(
        store,
        delegation_ref=delegation_ref,
        tenant_id=tenant_id,
        trust_context=context,
        action=action,
        resource_id=resource_id,
        amount=amount,
        currency=currency,
    )

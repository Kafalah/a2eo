# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from governance.delegation import DelegationDecision, authorize_delegation_ref


class AIPIdentityBindingError(RuntimeError):
    pass


@dataclass(frozen=True)
class AIPIdentityContext:
    """Trusted AIP transport identity mapped to the A2EO delegation subject.

    authenticated_aic must come from the trusted AIP identity/authentication layer
    (for example CAI/mTLS verification). message_sender_id is only a wire claim and
    is accepted only when it matches the authenticated AIC exactly.
    """

    authenticated_aic: str
    message_sender_id: str

    def delegation_subject(self) -> str:
        if not self.authenticated_aic or not self.message_sender_id:
            raise AIPIdentityBindingError("AIP identity values must be non-empty")
        if self.authenticated_aic != self.message_sender_id:
            raise AIPIdentityBindingError(
                "AIP senderId does not match the authenticated AIC; fail closed before delegation evaluation"
            )
        return self.authenticated_aic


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
    subject = AIPIdentityContext(
        authenticated_aic=authenticated_aic,
        message_sender_id=message_sender_id,
    ).delegation_subject()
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

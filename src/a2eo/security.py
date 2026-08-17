# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations


class AuthorizationError(Exception):
    pass


class IdentityRegistry:
    def __init__(self) -> None:
        self._caps: dict[tuple[str, str], set[str]] = {}

    def register(self, organization_id: str, agent_id: str, capabilities: set[str]) -> None:
        self._caps[(organization_id, agent_id)] = set(capabilities)

    def authorize(self, organization_id: str, agent_id: str, capability: str) -> None:
        caps = self._caps.get((organization_id, agent_id))
        if not caps or capability not in caps:
            raise AuthorizationError(
                f"Agent {organization_id}/{agent_id} is not authorized for {capability}"
            )

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any, Mapping

import httpx

from .contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult
from .sdk import EnterpriseConnectorBase
from .spi import ConnectorDescriptor


class ConnectorTransportError(RuntimeError):
    """HTTP/process-boundary failure with an intentionally unknown remote outcome."""


class HTTPEnterpriseConnector(EnterpriseConnectorBase):
    """Minimal HTTP Connector SDK adapter with no implicit mutation retry."""

    def __init__(
        self,
        *,
        base_url: str,
        descriptor: ConnectorDescriptor,
        timeout: float = 3.0,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.descriptor = descriptor
        self.timeout = float(timeout)
        self.headers = dict(headers or {})

    async def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self.headers) as client:
                response = await client.post(f"{self.base_url}{path}", json=body)
        except httpx.HTTPError as exc:
            raise ConnectorTransportError(f"connector transport failed: {exc!r}") from exc
        if response.status_code < 200 or response.status_code >= 300:
            # HTTP failure after a mutation or compensation request does not prove
            # rollback. The runtime keeps the corresponding Effect RESERVED.
            raise ConnectorTransportError(
                f"connector HTTP status {response.status_code}; remote mutation outcome is unknown"
            )
        try:
            data = response.json()
        except ValueError as exc:
            raise ConnectorTransportError("connector returned invalid JSON") from exc
        if not isinstance(data, dict):
            raise ConnectorTransportError("connector response must be an object")
        return data

    @staticmethod
    def _result(data: dict[str, Any], *, context: str) -> ConnectorResult:
        try:
            outcome = ConnectorOutcome(data["outcome"])
        except (KeyError, ValueError) as exc:
            raise ConnectorTransportError(f"connector {context} response has invalid outcome") from exc
        return ConnectorResult(
            outcome=outcome,
            external_ref=data.get("external_ref"),
            data=data.get("data") if isinstance(data.get("data"), dict) else {},
        )

    async def execute(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        self._require_operation(operation)
        data = await self._post(
            "/v1/execute", {"operation": operation, "effect_key": effect_key, "payload": payload}
        )
        return self._result(data, context="execute")

    async def lookup(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        cap = self._require_operation(operation)
        if not cap.supports_lookup_by_effect_key:
            return await super().lookup(operation=operation, effect_key=effect_key)
        data = await self._post(
            "/v1/lookup", {"operation": operation, "effect_key": effect_key}
        )
        return ReconciliationResult(
            status=data.get("status", "UNKNOWN"),
            external_ref=data.get("external_ref"),
            data=data.get("data") if isinstance(data.get("data"), dict) else {},
        )

    async def compensate(
        self,
        *,
        operation: str,
        effect_key: str,
        external_ref: str,
        reason: str,
        payload: dict[str, Any] | None = None,
    ) -> ConnectorResult:
        cap = self._require_operation(operation)
        if not cap.supports_compensation:
            return await super().compensate(
                operation=operation,
                effect_key=effect_key,
                external_ref=external_ref,
                reason=reason,
                payload=payload,
            )
        data = await self._post(
            "/v1/compensate",
            {
                "operation": operation,
                "effect_key": effect_key,
                "external_ref": external_ref,
                "reason": reason,
                "payload": payload or {},
            },
        )
        return self._result(data, context="compensate")

    async def lookup_compensation(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        cap = self._require_operation(operation)
        if not cap.compensation_supports_lookup_by_effect_key:
            return await super().lookup_compensation(operation=operation, effect_key=effect_key)
        data = await self._post(
            "/v1/compensation/lookup", {"operation": operation, "effect_key": effect_key}
        )
        return ReconciliationResult(
            status=data.get("status", "UNKNOWN"),
            external_ref=data.get("external_ref"),
            data=data.get("data") if isinstance(data.get("data"), dict) else {},
        )

    async def dry_run(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        cap = self._require_operation(operation)
        if not cap.supports_dry_run:
            return await super().dry_run(operation=operation, effect_key=effect_key, payload=payload)
        data = await self._post(
            "/v1/dry-run", {"operation": operation, "effect_key": effect_key, "payload": payload}
        )
        return self._result(data, context="dry-run")

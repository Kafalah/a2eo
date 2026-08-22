# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from typing import Any

import httpx

from .capabilities import ConnectorCapabilities
from .contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult, ReconciliationStatus
from .http import ConnectorTransportError
from .sdk import EnterpriseConnectorBase
from .spi import ConnectorDescriptor


PURCHASE_ORDER_CREATE = "purchase_order.create"


class ERPNextPurchaseOrderConnector(EnterpriseConnectorBase):
    """Reference ERPNext/Frappe connector for real Purchase Order creation.

    Safety model:
    - every remote mutation carries the stable A2EO ``effect_key`` in a configured
      Purchase Order custom field (default: ``custom_a2eo_effect_key``);
    - lookup by that field is used for reconciliation after an unknown outcome;
    - automatic replay is enabled only when the operator explicitly confirms that
      the server-side field is unique (``effect_key_unique=True``);
    - absence is never treated as authoritative proof of no effect;
    - no hidden HTTP retry is performed.

    The connector intentionally does not implement Purchase Order cancellation in
    the current alpha release. ERP business cancellation semantics vary by workflow and should not be
    approximated by an HTTP DELETE.
    """

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        api_secret: str,
        effect_field: str = "custom_a2eo_effect_key",
        effect_key_unique: bool = False,
        timeout: float = 8.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not base_url or not base_url.strip():
            raise ValueError("base_url is required")
        if not api_key or not api_secret:
            raise ValueError("ERPNext api_key and api_secret are required")
        if not effect_field or not effect_field.strip():
            raise ValueError("effect_field is required")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.api_secret = api_secret
        self.effect_field = effect_field.strip()
        self.effect_key_unique = bool(effect_key_unique)
        self.timeout = float(timeout)
        self.transport = transport
        cap = ConnectorCapabilities(
            supports_stable_idempotency_key=self.effect_key_unique,
            supports_lookup_by_effect_key=True,
            supports_compensation=False,
            supports_dry_run=False,
            not_found_proves_no_effect=False,
        )
        self.descriptor = ConnectorDescriptor(
            connector_id="erpnext.purchase-order.reference",
            system_type="ERP",
            operations=frozenset({PURCHASE_ORDER_CREATE}),
            operation_contracts={PURCHASE_ORDER_CREATE: cap},
        )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"token {self.api_key}:{self.api_secret}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "A2EO/0.4.6-alpha ERPNext-Reference-Connector",
        }

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> httpx.Response:
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self._headers(),
                transport=self.transport,
            ) as client:
                response = await client.request(
                    method,
                    f"{self.base_url}{path}",
                    params=params,
                    json=json_body,
                )
        except httpx.HTTPError as exc:
            raise ConnectorTransportError(
                f"ERPNext transport failed; remote outcome is unknown: {exc!r}"
            ) from exc
        if not (200 <= response.status_code < 300):
            # Even a server error returned after a mutation request is not proof
            # that the transaction did not commit.  Keep the Effect RESERVED.
            raise ConnectorTransportError(
                f"ERPNext HTTP {response.status_code}; remote mutation outcome is unknown"
            )
        return response

    @staticmethod
    def _object_json(response: httpx.Response, *, context: str) -> dict[str, Any]:
        try:
            data = response.json()
        except ValueError as exc:
            raise ConnectorTransportError(f"ERPNext {context} returned invalid JSON") from exc
        if not isinstance(data, dict):
            raise ConnectorTransportError(f"ERPNext {context} response must be an object")
        return data

    async def execute(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        self._require_operation(operation)
        if not effect_key or not effect_key.strip():
            raise ValueError("effect_key is required")
        if not isinstance(payload, dict) or not payload:
            raise ValueError("purchase order payload must be a non-empty object")

        # When the custom field is guaranteed unique by ERPNext, a replay first
        # resolves the existing document and therefore never emits a duplicate POST.
        if self.effect_key_unique:
            existing = await self.lookup(operation=operation, effect_key=effect_key)
            if existing.status == ReconciliationStatus.FOUND:
                return ConnectorResult(
                    ConnectorOutcome.COMPLETED,
                    external_ref=existing.external_ref,
                    data={**existing.data, "a2eo_replayed_from_lookup": True},
                )
            if existing.status == ReconciliationStatus.UNKNOWN:
                return ConnectorResult(
                    ConnectorOutcome.UNKNOWN,
                    data={"reason": "preflight_lookup_ambiguous"},
                )

        body = dict(payload)
        body[self.effect_field] = effect_key
        response = await self._request(
            "POST",
            "/api/resource/Purchase%20Order",
            json_body=body,
        )
        data = self._object_json(response, context="create")
        doc = data.get("data")
        if not isinstance(doc, dict) or not isinstance(doc.get("name"), str) or not doc["name"].strip():
            raise ConnectorTransportError(
                "ERPNext create response has no confirmed Purchase Order name; outcome is unknown"
            )
        external_ref = doc["name"].strip()
        return ConnectorResult(
            ConnectorOutcome.COMPLETED,
            external_ref=external_ref,
            data={
                "doctype": "Purchase Order",
                "name": external_ref,
                "effect_field": self.effect_field,
                "effect_key": effect_key,
                "docstatus": doc.get("docstatus"),
                "status": doc.get("status"),
            },
        )

    async def lookup(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        self._require_operation(operation)
        filters = [["Purchase Order", self.effect_field, "=", effect_key]]
        fields = ["name", self.effect_field, "docstatus", "status", "modified"]
        response = await self._request(
            "GET",
            "/api/resource/Purchase%20Order",
            params={
                "filters": json.dumps(filters, ensure_ascii=False, separators=(",", ":")),
                "fields": json.dumps(fields, ensure_ascii=False, separators=(",", ":")),
                "limit_page_length": "2",
            },
        )
        data = self._object_json(response, context="lookup")
        rows = data.get("data")
        if not isinstance(rows, list):
            raise ConnectorTransportError("ERPNext lookup response data must be an array")
        if len(rows) == 0:
            return ReconciliationResult(
                ReconciliationStatus.NOT_FOUND,
                data={
                    "doctype": "Purchase Order",
                    "effect_field": self.effect_field,
                    "effect_key": effect_key,
                    "authoritative_absence": False,
                },
            )
        if len(rows) != 1 or not isinstance(rows[0], dict):
            return ReconciliationResult(
                ReconciliationStatus.UNKNOWN,
                data={
                    "reason": "multiple_purchase_orders_for_effect_key",
                    "match_count": len(rows),
                    "effect_field": self.effect_field,
                    "effect_key": effect_key,
                },
            )
        row = rows[0]
        name = row.get("name")
        if not isinstance(name, str) or not name.strip():
            return ReconciliationResult(
                ReconciliationStatus.UNKNOWN,
                data={"reason": "matched_document_has_no_name"},
            )
        return ReconciliationResult(
            ReconciliationStatus.FOUND,
            external_ref=name.strip(),
            data={
                "doctype": "Purchase Order",
                "name": name.strip(),
                "effect_field": self.effect_field,
                "effect_key": effect_key,
                "docstatus": row.get("docstatus"),
                "status": row.get("status"),
                "modified": row.get("modified"),
            },
        )

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

import httpx

from .capabilities import ConnectorCapabilities
from .contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult, ReconciliationStatus
from .http import ConnectorTransportError
from .sdk import EnterpriseConnectorBase
from .spi import ConnectorDescriptor


PURCHASE_ORDER_CREATE = "purchase_order.create"


class OdooPurchaseOrderConnector(EnterpriseConnectorBase):
    """Odoo 19 External JSON-2 reference connector for ``purchase.order``.

    The connector intentionally accepts a native Odoo ``purchase.order`` values
    mapping.  A2EO injects one configured custom field containing the stable
    ``effect_key`` and never performs hidden HTTP retries.

    ``effect_key_unique=True`` is an operator assertion that the custom field is
    protected by a real server/database uniqueness constraint. Only then may the
    operation claim stable-key replay safety.
    """

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        database: str | None = None,
        effect_field: str = "x_a2eo_effect_key",
        effect_key_unique: bool = False,
        timeout: float = 8.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not base_url or not base_url.strip():
            raise ValueError("base_url is required")
        if not api_key or not api_key.strip():
            raise ValueError("Odoo api_key is required")
        if database is not None and not database.strip():
            raise ValueError("database must be non-empty when provided")
        if not effect_field or not effect_field.strip():
            raise ValueError("effect_field is required")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.database = database.strip() if database else None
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
            supports_async_confirmation=False,
            supports_cancellation=False,
            external_reference_stable=True,
        )
        self.descriptor = ConnectorDescriptor(
            connector_id="odoo19.purchase-order.reference",
            system_type="ERP",
            operations=frozenset({PURCHASE_ORDER_CREATE}),
            operation_contracts={PURCHASE_ORDER_CREATE: cap},
        )

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "A2EO/0.4.6-alpha Odoo19-JSON2-Reference-Connector",
        }
        if self.database:
            headers["X-Odoo-Database"] = self.database
        return headers

    async def _request(self, model: str, method: str, body: dict[str, Any]) -> httpx.Response:
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers=self._headers(),
                transport=self.transport,
            ) as client:
                response = await client.post(
                    f"{self.base_url}/json/2/{model}/{method}",
                    json=body,
                )
        except httpx.HTTPError as exc:
            raise ConnectorTransportError(
                f"Odoo JSON-2 transport failed; remote outcome is unknown: {exc!r}"
            ) from exc
        if not (200 <= response.status_code < 300):
            # After a mutation request, an HTTP error does not prove whether the
            # server transaction committed before the response path failed.
            raise ConnectorTransportError(
                f"Odoo JSON-2 HTTP {response.status_code}; remote mutation outcome is unknown"
            )
        return response

    @staticmethod
    def _json(response: httpx.Response, *, context: str) -> Any:
        try:
            return response.json()
        except ValueError as exc:
            raise ConnectorTransportError(f"Odoo {context} returned invalid JSON") from exc

    async def execute(self, *, operation: str, effect_key: str, payload: dict[str, Any]) -> ConnectorResult:
        self._require_operation(operation)
        if not effect_key or not effect_key.strip():
            raise ValueError("effect_key is required")
        if not isinstance(payload, dict) or not payload:
            raise ValueError("purchase order payload must be a non-empty object")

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

        values = dict(payload)
        values[self.effect_field] = effect_key
        response = await self._request(
            "purchase.order",
            "create",
            {"vals_list": values},
        )
        data = self._json(response, context="create")
        if isinstance(data, int) and data > 0:
            record_id = data
        elif isinstance(data, list) and len(data) == 1 and isinstance(data[0], int) and data[0] > 0:
            record_id = data[0]
        else:
            raise ConnectorTransportError(
                "Odoo create response has no confirmed purchase.order id; outcome is unknown"
            )
        external_ref = f"odoo:purchase.order:{record_id}"
        return ConnectorResult(
            ConnectorOutcome.COMPLETED,
            external_ref=external_ref,
            data={
                "model": "purchase.order",
                "id": record_id,
                "effect_field": self.effect_field,
                "effect_key": effect_key,
            },
        )

    async def lookup(self, *, operation: str, effect_key: str) -> ReconciliationResult:
        self._require_operation(operation)
        if not effect_key or not effect_key.strip():
            raise ValueError("effect_key is required")
        response = await self._request(
            "purchase.order",
            "search_read",
            {
                "domain": [[self.effect_field, "=", effect_key]],
                "fields": ["id", "name", self.effect_field, "state", "write_date"],
                "limit": 2,
            },
        )
        rows = self._json(response, context="lookup")
        if not isinstance(rows, list):
            raise ConnectorTransportError("Odoo search_read response must be an array")
        if not rows:
            return ReconciliationResult(
                ReconciliationStatus.NOT_FOUND,
                data={
                    "model": "purchase.order",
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
        record_id = row.get("id")
        if not isinstance(record_id, int) or record_id <= 0:
            return ReconciliationResult(
                ReconciliationStatus.UNKNOWN,
                data={"reason": "matched_record_has_no_valid_id"},
            )
        external_ref = f"odoo:purchase.order:{record_id}"
        return ReconciliationResult(
            ReconciliationStatus.FOUND,
            external_ref=external_ref,
            data={
                "model": "purchase.order",
                "id": record_id,
                "name": row.get("name"),
                "effect_field": self.effect_field,
                "effect_key": effect_key,
                "state": row.get("state"),
                "write_date": row.get("write_date"),
            },
        )

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import unittest

import httpx

from connectors.contracts import ConnectorOutcome, ReconciliationStatus
from connectors.erpnext import ERPNextPurchaseOrderConnector, PURCHASE_ORDER_CREATE
from connectors.http import ConnectorTransportError


class ERPNextConnectorV044Tests(unittest.IsolatedAsyncioTestCase):
    def connector(self, handler, *, unique=False):
        return ERPNextPurchaseOrderConnector(
            base_url="https://erp.example.cn",
            api_key="key",
            api_secret="secret",
            effect_key_unique=unique,
            transport=httpx.MockTransport(handler),
        )

    async def test_create_purchase_order_carries_effect_key_and_token_auth(self):
        seen = {}

        def handler(request: httpx.Request):
            seen["auth"] = request.headers.get("Authorization")
            seen["body"] = json.loads(request.content.decode())
            return httpx.Response(200, json={"data": {"name": "PUR-ORD-0001", "docstatus": 0}})

        c = self.connector(handler)
        result = await c.execute(
            operation=PURCHASE_ORDER_CREATE,
            effect_key="effect-cn-001",
            payload={"supplier": "供应商A", "company": "示例制造", "items": [{"item_code": "MAT-1", "qty": 2}]},
        )
        self.assertEqual(result.outcome, ConnectorOutcome.COMPLETED)
        self.assertEqual(result.external_ref, "PUR-ORD-0001")
        self.assertEqual(seen["auth"], "token key:secret")
        self.assertEqual(seen["body"]["custom_a2eo_effect_key"], "effect-cn-001")

    async def test_lookup_found_returns_external_reference(self):
        def handler(request: httpx.Request):
            self.assertEqual(request.method, "GET")
            return httpx.Response(200, json={"data": [{"name": "PUR-ORD-0002", "custom_a2eo_effect_key": "effect-2"}]})

        result = await self.connector(handler).lookup(operation=PURCHASE_ORDER_CREATE, effect_key="effect-2")
        self.assertEqual(result.status, ReconciliationStatus.FOUND)
        self.assertEqual(result.external_ref, "PUR-ORD-0002")

    async def test_lookup_not_found_is_not_authoritative_absence(self):
        c = self.connector(lambda request: httpx.Response(200, json={"data": []}))
        result = await c.lookup(operation=PURCHASE_ORDER_CREATE, effect_key="missing")
        self.assertEqual(result.status, ReconciliationStatus.NOT_FOUND)
        self.assertFalse(result.data["authoritative_absence"])
        self.assertFalse(c.descriptor.safety_for(PURCHASE_ORDER_CREATE).not_found_proves_no_effect)

    async def test_duplicate_effect_key_in_erpnext_is_ambiguous(self):
        c = self.connector(lambda request: httpx.Response(200, json={"data": [{"name": "PO-1"}, {"name": "PO-2"}]}))
        result = await c.lookup(operation=PURCHASE_ORDER_CREATE, effect_key="dup")
        self.assertEqual(result.status, ReconciliationStatus.UNKNOWN)
        self.assertEqual(result.data["match_count"], 2)

    async def test_http_failure_after_mutation_is_unknown_not_rejected(self):
        c = self.connector(lambda request: httpx.Response(500, json={"exc": "upstream"}))
        with self.assertRaises(ConnectorTransportError):
            await c.execute(operation=PURCHASE_ORDER_CREATE, effect_key="effect-500", payload={"supplier": "A"})

    async def test_network_timeout_is_unknown(self):
        def handler(request: httpx.Request):
            raise httpx.ReadTimeout("lost response", request=request)

        c = self.connector(handler)
        with self.assertRaises(ConnectorTransportError):
            await c.execute(operation=PURCHASE_ORDER_CREATE, effect_key="effect-timeout", payload={"supplier": "A"})

    async def test_stable_retry_is_disabled_until_unique_field_is_explicit(self):
        unsafe = self.connector(lambda request: httpx.Response(200, json={"data": []}), unique=False)
        safe = self.connector(lambda request: httpx.Response(200, json={"data": []}), unique=True)
        self.assertFalse(unsafe.descriptor.safety_for(PURCHASE_ORDER_CREATE).supports_stable_idempotency_key)
        self.assertTrue(safe.descriptor.safety_for(PURCHASE_ORDER_CREATE).supports_stable_idempotency_key)

    async def test_unique_effect_key_replay_resolves_existing_before_post(self):
        methods = []

        def handler(request: httpx.Request):
            methods.append(request.method)
            if request.method == "GET":
                return httpx.Response(200, json={"data": [{"name": "PUR-ORD-EXISTING"}]})
            self.fail("POST must not occur when unique effect key already exists")

        c = self.connector(handler, unique=True)
        result = await c.execute(operation=PURCHASE_ORDER_CREATE, effect_key="stable-1", payload={"supplier": "A"})
        self.assertEqual(result.external_ref, "PUR-ORD-EXISTING")
        self.assertTrue(result.data["a2eo_replayed_from_lookup"])
        self.assertEqual(methods, ["GET"])

    async def test_reference_connector_does_not_fake_business_compensation(self):
        c = self.connector(lambda request: httpx.Response(200, json={"data": []}))
        cap = c.descriptor.safety_for(PURCHASE_ORDER_CREATE)
        self.assertFalse(cap.supports_compensation)
        result = await c.compensate(
            operation=PURCHASE_ORDER_CREATE,
            effect_key="comp-1",
            external_ref="PUR-ORD-0001",
            reason="demo",
        )
        self.assertEqual(result.outcome, ConnectorOutcome.REJECTED)
        self.assertEqual(result.data["reason"], "COMPENSATION_NOT_SUPPORTED")


if __name__ == "__main__":
    unittest.main()

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import unittest

import httpx

from a2eo.conformance import ConformanceLevel, guarantee_profile_for
from connectors.contracts import ConnectorOutcome, ReconciliationStatus
from connectors.http import ConnectorTransportError
from connectors.odoo import OdooPurchaseOrderConnector, PURCHASE_ORDER_CREATE


class OdooConnectorV046Tests(unittest.IsolatedAsyncioTestCase):
    def connector(self, handler, *, unique=False, database="demo"):
        return OdooPurchaseOrderConnector(
            base_url="https://odoo.example.cn",
            api_key="api-key",
            database=database,
            effect_key_unique=unique,
            transport=httpx.MockTransport(handler),
        )

    async def test_create_uses_json2_bearer_and_injects_effect_key(self):
        seen = {}

        def handler(request: httpx.Request):
            seen["url"] = str(request.url)
            seen["auth"] = request.headers.get("Authorization")
            seen["db"] = request.headers.get("X-Odoo-Database")
            seen["body"] = json.loads(request.content.decode())
            return httpx.Response(200, json=42)

        c = self.connector(handler)
        result = await c.execute(
            operation=PURCHASE_ORDER_CREATE,
            effect_key="effect-odoo-1",
            payload={"partner_id": 7, "order_line": []},
        )
        self.assertEqual(result.outcome, ConnectorOutcome.COMPLETED)
        self.assertEqual(result.external_ref, "odoo:purchase.order:42")
        self.assertTrue(seen["url"].endswith("/json/2/purchase.order/create"))
        self.assertEqual(seen["auth"], "bearer api-key")
        self.assertEqual(seen["db"], "demo")
        self.assertEqual(seen["body"]["vals_list"]["x_a2eo_effect_key"], "effect-odoo-1")

    async def test_lookup_found_uses_single_search_read_call(self):
        def handler(request: httpx.Request):
            self.assertTrue(str(request.url).endswith("/json/2/purchase.order/search_read"))
            body = json.loads(request.content.decode())
            self.assertEqual(body["limit"], 2)
            return httpx.Response(200, json=[{"id": 9, "name": "P00009", "x_a2eo_effect_key": "e9", "state": "draft"}])

        result = await self.connector(handler).lookup(operation=PURCHASE_ORDER_CREATE, effect_key="e9")
        self.assertEqual(result.status, ReconciliationStatus.FOUND)
        self.assertEqual(result.external_ref, "odoo:purchase.order:9")
        self.assertEqual(result.data["name"], "P00009")

    async def test_lookup_not_found_is_deliberately_non_authoritative(self):
        c = self.connector(lambda request: httpx.Response(200, json=[]))
        result = await c.lookup(operation=PURCHASE_ORDER_CREATE, effect_key="missing")
        self.assertEqual(result.status, ReconciliationStatus.NOT_FOUND)
        self.assertFalse(result.data["authoritative_absence"])
        self.assertFalse(c.descriptor.safety_for(PURCHASE_ORDER_CREATE).not_found_proves_no_effect)

    async def test_duplicate_external_objects_are_ambiguous(self):
        rows = [{"id": 1}, {"id": 2}]
        result = await self.connector(lambda request: httpx.Response(200, json=rows)).lookup(
            operation=PURCHASE_ORDER_CREATE, effect_key="dup"
        )
        self.assertEqual(result.status, ReconciliationStatus.UNKNOWN)
        self.assertEqual(result.data["match_count"], 2)

    async def test_response_loss_after_create_is_unknown(self):
        def handler(request: httpx.Request):
            raise httpx.ReadTimeout("response lost", request=request)

        with self.assertRaises(ConnectorTransportError):
            await self.connector(handler).execute(
                operation=PURCHASE_ORDER_CREATE,
                effect_key="lost",
                payload={"partner_id": 7},
            )

    async def test_http_5xx_after_mutation_is_unknown(self):
        c = self.connector(lambda request: httpx.Response(500, json={"error": "upstream"}))
        with self.assertRaises(ConnectorTransportError):
            await c.execute(operation=PURCHASE_ORDER_CREATE, effect_key="e500", payload={"partner_id": 7})

    async def test_unique_effect_key_replay_resolves_existing_before_create(self):
        calls = []

        def handler(request: httpx.Request):
            calls.append(str(request.url))
            if str(request.url).endswith("/search_read"):
                return httpx.Response(200, json=[{"id": 77, "name": "P00077"}])
            self.fail("create must not run when unique effect key already exists")

        c = self.connector(handler, unique=True)
        result = await c.execute(operation=PURCHASE_ORDER_CREATE, effect_key="stable", payload={"partner_id": 7})
        self.assertEqual(result.external_ref, "odoo:purchase.order:77")
        self.assertTrue(result.data["a2eo_replayed_from_lookup"])
        self.assertEqual(len(calls), 1)

    def test_guarantee_profile_changes_only_with_real_uniqueness_assertion(self):
        weak = self.connector(lambda request: httpx.Response(200, json=[]), unique=False)
        strong = self.connector(lambda request: httpx.Response(200, json=[]), unique=True)
        self.assertEqual(guarantee_profile_for(weak, PURCHASE_ORDER_CREATE).conformance_level, ConformanceLevel.L1_RECONCILABLE)
        self.assertEqual(guarantee_profile_for(strong, PURCHASE_ORDER_CREATE).conformance_level, ConformanceLevel.L2_REPLAY_SAFE)

    async def test_reference_connector_does_not_fake_purchase_order_rollback(self):
        c = self.connector(lambda request: httpx.Response(200, json=[]))
        result = await c.compensate(
            operation=PURCHASE_ORDER_CREATE,
            effect_key="comp-1",
            external_ref="odoo:purchase.order:42",
            reason="demo",
        )
        self.assertEqual(result.outcome, ConnectorOutcome.REJECTED)
        self.assertEqual(result.data["reason"], "COMPENSATION_NOT_SUPPORTED")


if __name__ == "__main__":
    unittest.main()

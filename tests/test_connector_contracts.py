# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import unittest

from connectors.capabilities import ConnectorCapabilities, mutation_safety_mode
from connectors.fake import InMemoryProcurementConnector, InMemoryTransportConnector


class ConnectorContractTests(unittest.IsolatedAsyncioTestCase):
    async def test_po_stable_key_deduplicates(self):
        c=InMemoryProcurementConnector()
        a=await c.create_purchase_order(effect_key="task1:po",payload={"amount":100})
        b=await c.create_purchase_order(effect_key="task1:po",payload={"amount":100})
        self.assertEqual(a.external_ref,b.external_ref)
        self.assertEqual(len(c.by_key),1)

    async def test_po_lookup_supports_reconciliation(self):
        c=InMemoryProcurementConnector()
        created=await c.create_purchase_order(effect_key="task1:po",payload={"amount":100})
        found=await c.lookup_purchase_order(effect_key="task1:po")
        self.assertEqual(found.status,"FOUND"); self.assertEqual(found.external_ref,created.external_ref)

    async def test_transport_cancel_compensation(self):
        c=InMemoryTransportConnector()
        created=await c.book_transport(effect_key="task1:booking",payload={"route":"A-B"})
        result=await c.cancel_transport_booking(external_ref=created.external_ref,reason="upstream rollback")
        self.assertTrue(result.data["canceled"]); self.assertIn(created.external_ref,c.canceled)

    def test_safety_mode_prefers_stable_idempotency(self):
        cap=ConnectorCapabilities(True,True,True,False)
        self.assertEqual(mutation_safety_mode(cap),"AUTO_RETRY_WITH_STABLE_KEY")

    def test_safety_mode_reconcile_before_retry(self):
        cap=ConnectorCapabilities(False,True,True,False)
        self.assertEqual(mutation_safety_mode(cap),"RECONCILE_FOUND_ONLY_MANUAL_ON_ABSENCE")

    def test_safety_mode_manual_when_unprovable(self):
        cap=ConnectorCapabilities(False,False,False,False)
        self.assertEqual(mutation_safety_mode(cap),"MANUAL_RECONCILIATION_REQUIRED")

if __name__ == '__main__': unittest.main()

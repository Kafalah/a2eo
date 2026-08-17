# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest

from connectors.contracts import ReconciliationResult
from connectors.fake import InMemoryProcurementConnector
from hosted.store import Store
from reliability.reconciliation import reconcile_reserved_effect


class ReconciliationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.store=Store(f"{self.tmp.name}/db.sqlite")
        self.task,_=self.store.create_task("tenant-a",{"x":1},"idem-task-001")

    async def asyncTearDown(self): self.tmp.cleanup()

    async def test_found_external_effect_completes_local_ledger(self):
        c=InMemoryProcurementConnector()
        remote=await c.create_purchase_order(effect_key="po-1",payload={"amount":100})
        self.store.reserve_effect(self.task["task_id"],"po-1","purchase_order.create",{"amount":100})
        d=await reconcile_reserved_effect(store=self.store,task_id=self.task["task_id"],effect_key="po-1",
            lookup=lambda key:c.lookup_purchase_order(effect_key=key),downstream_retry_safe=True)
        self.assertEqual(d.outcome,"CONFIRMED"); self.assertEqual(d.effect["external_ref"],remote.external_ref)

    async def test_not_found_retry_safe_allows_same_key_retry(self):
        c=InMemoryProcurementConnector()
        self.store.reserve_effect(self.task["task_id"],"po-2","purchase_order.create",{"amount":100})
        d=await reconcile_reserved_effect(store=self.store,task_id=self.task["task_id"],effect_key="po-2",
            lookup=lambda key:c.lookup_purchase_order(effect_key=key),downstream_retry_safe=True)
        self.assertEqual(d.outcome,"RETRY_ALLOWED")

    async def test_not_found_non_retry_safe_requires_manual(self):
        c=InMemoryProcurementConnector()
        self.store.reserve_effect(self.task["task_id"],"po-3","purchase_order.create",{"amount":100})
        d=await reconcile_reserved_effect(store=self.store,task_id=self.task["task_id"],effect_key="po-3",
            lookup=lambda key:c.lookup_purchase_order(effect_key=key),downstream_retry_safe=False)
        self.assertEqual(d.outcome,"MANUAL_REVIEW")

    async def test_unknown_requires_manual(self):
        async def lookup(_): return ReconciliationResult("UNKNOWN")
        self.store.reserve_effect(self.task["task_id"],"po-4","purchase_order.create",{"amount":100})
        d=await reconcile_reserved_effect(store=self.store,task_id=self.task["task_id"],effect_key="po-4",
            lookup=lookup,downstream_retry_safe=True)
        self.assertEqual(d.outcome,"MANUAL_REVIEW")

if __name__ == '__main__': unittest.main()

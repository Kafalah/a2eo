# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import tempfile
import unittest

from hosted.models import TaskState
from hosted.store import Store
from reliability.effects import AmbiguousSideEffect, CompensationFailed, compensate_completed_effects, execute_effect


class EffectExecutionSafetyTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="a2eo-effects-")
        self.store = Store(self.td.name + "/effects.db")
        self.task, _ = self.store.create_task("tenant-a", {
            "part_number":"6205-2RS","quantity":2,"deadline_hours":8,"max_total_cost":2000,
            "currency":"CNY","destination_id":"plant-a","metadata":{}
        }, None)
        self.claim = self.store.claim_next("worker-a", lease_seconds=30, max_attempts=3)

    def tearDown(self):
        self.td.cleanup()

    def run_async(self, coro):
        return asyncio.run(coro)

    def test_success_is_persisted_and_replay_does_not_call_remote(self):
        calls=[]
        async def invoke(key):
            calls.append(key); return "PO-001", {"status":"created"}
        first=self.run_async(execute_effect(store=self.store,task_id=self.task["task_id"],worker_id="worker-a",
            lease_token=self.claim["lease_token"],effect_key="po:create:1",effect_type="purchase_order.create",
            request={"supplier":"supplier-a"},invoke=invoke,downstream_retry_safe=True))
        second=self.run_async(execute_effect(store=self.store,task_id=self.task["task_id"],worker_id="worker-a",
            lease_token=self.claim["lease_token"],effect_key="po:create:1",effect_type="purchase_order.create",
            request={"supplier":"supplier-a"},invoke=invoke,downstream_retry_safe=True))
        self.assertEqual(first.effect["status"],"COMPLETED"); self.assertEqual(second.effect["status"],"COMPLETED")
        self.assertEqual(calls,["po:create:1"]); self.assertFalse(second.external_call_performed)

    def test_reserved_ambiguous_effect_fails_closed_without_downstream_dedupe(self):
        self.store.reserve_effect(self.task["task_id"],"po:create:2","purchase_order.create",{"supplier":"supplier-a"})
        calls=[]
        async def invoke(key): calls.append(key); return "PO-002",{}
        with self.assertRaises(AmbiguousSideEffect):
            self.run_async(execute_effect(store=self.store,task_id=self.task["task_id"],worker_id="worker-a",
                lease_token=self.claim["lease_token"],effect_key="po:create:2",effect_type="purchase_order.create",
                request={"supplier":"supplier-a"},invoke=invoke,downstream_retry_safe=False))
        self.assertEqual(calls,[])

    def test_reserved_effect_can_retry_only_when_downstream_retry_safe(self):
        self.store.reserve_effect(self.task["task_id"],"book:1","transport.book",{"route":"R1"})
        calls=[]
        async def invoke(key): calls.append(key); return "BOOK-001",{"status":"booked"}
        r=self.run_async(execute_effect(store=self.store,task_id=self.task["task_id"],worker_id="worker-a",
            lease_token=self.claim["lease_token"],effect_key="book:1",effect_type="transport.book",
            request={"route":"R1"},invoke=invoke,downstream_retry_safe=True))
        self.assertTrue(r.replayed); self.assertEqual(calls,["book:1"]); self.assertEqual(r.effect["status"],"COMPLETED")

    def test_lost_lease_blocks_external_call(self):
        # Expire/reclaim by directly making the old lease stale then claim with a new worker.
        with self.store.conn() as c:
            c.execute("UPDATE tasks SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id=?",(self.task["task_id"],))
        self.store.claim_next("worker-b",lease_seconds=30,max_attempts=3)
        calls=[]
        async def invoke(key): calls.append(key); return "PO-X",{}
        with self.assertRaises(Exception):
            self.run_async(execute_effect(store=self.store,task_id=self.task["task_id"],worker_id="worker-a",
                lease_token=self.claim["lease_token"],effect_key="po:stale",effect_type="purchase_order.create",
                request={},invoke=invoke,downstream_retry_safe=True))
        self.assertEqual(calls,[])

    def test_compensation_runs_reverse_order(self):
        for key,typ,ref in [("po:1","purchase_order.create","PO-1"),("book:1","transport.book","B-1")]:
            self.store.reserve_effect(self.task["task_id"],key,typ,{"k":key})
            self.store.complete_effect(self.task["task_id"],key,external_ref=ref,result={"ok":True})
        order=[]
        async def undo_po(effect): order.append(effect["effect_key"]); return {"action":"cancel_po"}
        async def undo_book(effect): order.append(effect["effect_key"]); return {"action":"cancel_booking"}
        out=self.run_async(compensate_completed_effects(store=self.store,task_id=self.task["task_id"],handlers={
            "purchase_order.create":undo_po,"transport.book":undo_book}))
        self.assertEqual(order,["book:1","po:1"]); self.assertTrue(all(x["status"]=="COMPENSATED" for x in out))

    def test_missing_compensation_handler_fails_closed(self):
        self.store.reserve_effect(self.task["task_id"],"po:1","purchase_order.create",{})
        self.store.complete_effect(self.task["task_id"],"po:1",external_ref="PO-1",result={})
        with self.assertRaises(CompensationFailed):
            self.run_async(compensate_completed_effects(store=self.store,task_id=self.task["task_id"],handlers={}))


if __name__ == "__main__": unittest.main(verbosity=2)

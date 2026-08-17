# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from connectors.fake import InMemoryProcurementConnector, InMemoryTransportConnector
from hosted.store import Store
from reliability.delegated_execution import (
    DelegatedExecutionDenied, create_purchase_order_with_delegation, book_transport_with_delegation,
)


class DelegatedExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.store=Store(f"{self.tmp.name}/db.sqlite")
        task,_=self.store.create_task("tenant-a",{"job":"demo"},"idem-delegated-001")
        self.task=self.store.claim_next("worker-1",lease_seconds=60)
        self.store.put_delegation({
            "grant_id":"grant-exec","tenant_id":"tenant-a","issuer_principal":"manager-1","delegate_agent_id":"factory-agent",
            "allowed_actions":["purchase_order.create","transport.book"],"resource_prefixes":["plant-a/"],
            "max_amount":5000,"currency":"CNY","expires_at":(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat().replace('+00:00','Z')
        })
    async def asyncTearDown(self): self.tmp.cleanup()

    async def test_authorized_po_executes_once(self):
        c=InMemoryProcurementConnector()
        kw=dict(store=self.store,connector=c,task_id=self.task['task_id'],worker_id='worker-1',lease_token=self.task['lease_token'],
                delegation_ref='grant-exec',tenant_id='tenant-a',delegate_agent_id='factory-agent',resource_id='plant-a/PO/001',
                amount=1000,currency='CNY',payload={'part':'6205','qty':2})
        a=await create_purchase_order_with_delegation(**kw)
        b=await create_purchase_order_with_delegation(**kw)
        self.assertEqual(a['external_ref'],b['external_ref']); self.assertEqual(len(c.by_key),1)

    async def test_amount_over_delegation_never_calls_connector(self):
        c=InMemoryProcurementConnector()
        with self.assertRaises(DelegatedExecutionDenied):
            await create_purchase_order_with_delegation(
                store=self.store,connector=c,task_id=self.task['task_id'],worker_id='worker-1',lease_token=self.task['lease_token'],
                delegation_ref='grant-exec',tenant_id='tenant-a',delegate_agent_id='factory-agent',resource_id='plant-a/PO/002',
                amount=9000,currency='CNY',payload={'part':'6205','qty':20})
        self.assertEqual(len(c.by_key),0)

    async def test_unknown_grant_never_calls_connector(self):
        c=InMemoryProcurementConnector()
        with self.assertRaises(DelegatedExecutionDenied):
            await create_purchase_order_with_delegation(
                store=self.store,connector=c,task_id=self.task['task_id'],worker_id='worker-1',lease_token=self.task['lease_token'],
                delegation_ref='agent-invented',tenant_id='tenant-a',delegate_agent_id='factory-agent',resource_id='plant-a/PO/003',
                amount=100,currency='CNY',payload={'part':'6205','qty':1})
        self.assertEqual(len(c.by_key),0)

    async def test_transport_booking_uses_same_delegation_model(self):
        c=InMemoryTransportConnector()
        effect=await book_transport_with_delegation(
            store=self.store,connector=c,task_id=self.task['task_id'],worker_id='worker-1',lease_token=self.task['lease_token'],
            delegation_ref='grant-exec',tenant_id='tenant-a',delegate_agent_id='factory-agent',resource_id='plant-a/SHIP/001',
            amount=400,currency='CNY',payload={'route':'supplier-a->plant-a'})
        self.assertTrue(effect['external_ref'].startswith('BOOK-'))

if __name__ == '__main__': unittest.main()

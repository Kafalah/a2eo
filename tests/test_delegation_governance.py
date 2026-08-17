# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from governance.delegation import authorize_delegation_ref
from hosted.store import Store


class DelegationGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=Store(f"{self.tmp.name}/db.sqlite")
        self.now=datetime.now(timezone.utc)
        self.grant={
            "grant_id":"grant-001","tenant_id":"tenant-a","issuer_principal":"procurement-manager-1",
            "delegate_agent_id":"factory-agent","status":"ACTIVE",
            "allowed_actions":["purchase_order.create","transport.book"],
            "resource_prefixes":["plant-a/"],"max_amount":5000,"currency":"CNY",
            "expires_at":(self.now+timedelta(hours=1)).isoformat().replace('+00:00','Z'),"metadata":{}
        }
        self.store.put_delegation(self.grant)

    def tearDown(self): self.tmp.cleanup()

    def auth(self, **kw):
        base=dict(delegation_ref="grant-001",tenant_id="tenant-a",delegate_agent_id="factory-agent",
                  action="purchase_order.create",resource_id="plant-a/PO/001",amount=1000,currency="CNY",now=self.now)
        base.update(kw)
        return authorize_delegation_ref(self.store,**base)

    def test_allowed_within_scope(self): self.assertTrue(self.auth().allowed)
    def test_amount_limit_enforced(self): self.assertEqual(self.auth(amount=6000).code,"DELEGATION_AMOUNT_EXCEEDED")
    def test_resource_scope_enforced(self): self.assertEqual(self.auth(resource_id="plant-b/PO/001").code,"DELEGATION_RESOURCE_DENIED")
    def test_agent_subject_enforced(self): self.assertEqual(self.auth(delegate_agent_id="supplier-agent").code,"DELEGATION_SUBJECT_MISMATCH")
    def test_action_scope_enforced(self): self.assertEqual(self.auth(action="payment.execute").code,"DELEGATION_ACTION_DENIED")
    def test_expiry_enforced(self): self.assertEqual(self.auth(now=self.now+timedelta(hours=2)).code,"DELEGATION_EXPIRED")
    def test_revocation_enforced(self):
        self.store.revoke_delegation("grant-001","tenant-a")
        self.assertEqual(self.auth().code,"DELEGATION_INACTIVE")
    def test_unknown_reference_fails_closed(self):
        self.assertEqual(self.auth(delegation_ref="invented-by-agent").code,"DELEGATION_NOT_FOUND")
    def test_cross_tenant_reference_not_visible(self):
        self.assertEqual(self.auth(tenant_id="tenant-b").code,"DELEGATION_NOT_FOUND")

if __name__ == '__main__': unittest.main()

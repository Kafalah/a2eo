# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from bindings.aip.identity import AIPIdentityBindingError, authorize_aip_delegation_ref
from hosted.store import Store


AIC = "1.2.156.3088.1.1.34C2.478BDF.3GF546.0JU4"
OTHER_AIC = "1.2.156.3088.1.1.34C2.478BDF.3GF546.0JU5"


class AIPIdentityMappingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(f"{self.tmp.name}/db.sqlite")
        self.store.put_delegation({
            "grant_id": "grant-aip-1", "tenant_id": "tenant-a", "issuer_principal": "manager-1",
            "delegate_agent_id": AIC, "allowed_actions": ["purchase_order.create"],
            "resource_prefixes": ["plant-a/"], "max_amount": 5000, "currency": "CNY",
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
        })

    def tearDown(self):
        self.tmp.cleanup()

    def test_authenticated_aic_maps_to_delegation_subject(self):
        decision = authorize_aip_delegation_ref(
            self.store, delegation_ref="grant-aip-1", tenant_id="tenant-a",
            authenticated_aic=AIC, message_sender_id=AIC, action="purchase_order.create",
            resource_id="plant-a/PO/001", amount=1000, currency="CNY",
        )
        self.assertTrue(decision.allowed)

    def test_wire_sender_cannot_impersonate_authenticated_aic(self):
        with self.assertRaises(AIPIdentityBindingError):
            authorize_aip_delegation_ref(
                self.store, delegation_ref="grant-aip-1", tenant_id="tenant-a",
                authenticated_aic=AIC, message_sender_id=OTHER_AIC, action="purchase_order.create",
                resource_id="plant-a/PO/001", amount=1000, currency="CNY",
            )

    def test_valid_transport_identity_still_needs_matching_delegation_subject(self):
        decision = authorize_aip_delegation_ref(
            self.store, delegation_ref="grant-aip-1", tenant_id="tenant-a",
            authenticated_aic=OTHER_AIC, message_sender_id=OTHER_AIC, action="purchase_order.create",
            resource_id="plant-a/PO/001", amount=1000, currency="CNY",
        )
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.code, "DELEGATION_SUBJECT_MISMATCH")

    def test_unknown_delegation_remains_fail_closed(self):
        decision = authorize_aip_delegation_ref(
            self.store, delegation_ref="missing", tenant_id="tenant-a",
            authenticated_aic=AIC, message_sender_id=AIC, action="purchase_order.create",
            resource_id="plant-a/PO/001", amount=1000, currency="CNY",
        )
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.code, "DELEGATION_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()

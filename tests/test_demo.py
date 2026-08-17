# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
import unittest
from datetime import timedelta
from src.a2eo.scenarios import build_demo
from src.a2eo.policy import PolicyEngine
from src.a2eo.utils import utcnow, iso


class DemoTests(unittest.TestCase):
    def test_tc001_happy_path_selects_feasible_supplier(self):
        orch, ctx = build_demo()
        result = orch.run()
        self.assertEqual(result.status, "CLOSED")
        self.assertEqual(result.reason, "SUCCESS")
        self.assertEqual(result.selected_supplier, "supplier-a")
        self.assertTrue(result.audit_valid)

    def test_tc003_quote_expired_policy_denies(self):
        now = utcnow()
        engine = PolicyEngine()
        requirement = {"quantity": 2, "created_at": iso(now), "required_delivery_at": iso(now + timedelta(hours=8))}
        quote = {"approved_supplier": True, "quote_valid_until": iso(now - timedelta(minutes=1)), "offered_quantity": 2, "prep_hours": 1, "unit_price": 320}
        transport = {"transit_hours": 5, "cost": 400}
        decision = engine.evaluate(requirement=requirement, quote=quote, transport=transport, now=now)
        self.assertEqual(decision.reason_code, "QUOTE_EXPIRED")

    def test_tc004_duplicate_po_is_idempotent(self):
        orch, ctx = build_demo()
        proc = ctx["procurement"]
        po1, replay1 = proc.create_po(supplier_id="supplier-a", part_number="6205-2RS", quantity=2, unit_price=320, currency="CNY", idempotency_key="same-key")
        po2, replay2 = proc.create_po(supplier_id="supplier-a", part_number="6205-2RS", quantity=2, unit_price=320, currency="CNY", idempotency_key="same-key")
        self.assertFalse(replay1)
        self.assertTrue(replay2)
        self.assertEqual(po1["po_id"], po2["po_id"])
        self.assertEqual(len(proc.pos), 1)

    def test_tc005_supplier_reject(self):
        orch, _ = build_demo(reject_a=True)
        result = orch.run()
        self.assertEqual(result.reason, "SUPPLIER_REJECTED")

    def test_tc007_no_asn_can_still_close(self):
        orch, _ = build_demo()
        result = orch.run(include_asn=False)
        self.assertEqual(result.status, "CLOSED")
        self.assertFalse(result.details["receipt"]["asn_present"])

    def test_tc008_deadline_failure(self):
        orch, _ = build_demo()
        result = orch.run(deadline_hours=4)
        self.assertEqual(result.status, "FAILED")
        self.assertEqual(result.reason, "NO_FEASIBLE_PLAN")

    def test_tc009_human_approval(self):
        orch, _ = build_demo(auto_limit=500)
        result = orch.run(human_approval="APPROVE")
        self.assertEqual(result.status, "CLOSED")

    def test_tc010_human_rejected(self):
        orch, _ = build_demo(auto_limit=500)
        result = orch.run(human_approval="REJECT")
        self.assertEqual(result.reason, "HUMAN_REJECTED")

    def test_tc011_partial_delivery_stays_open(self):
        orch, _ = build_demo()
        result = orch.run(received_quantity=1)
        self.assertEqual(result.status, "OPEN")
        self.assertEqual(result.reason, "PARTIAL_RECEIPT")

    def test_tc012_unauthorized_agent_quote_is_ignored(self):
        orch, ctx = build_demo(register_a=False)
        result = orch.run()
        # Supplier B is authorized but too slow, so no feasible plan.
        self.assertEqual(result.reason, "NO_FEASIBLE_PLAN")
        events = [r.event_type for r in ctx["audit"].records]
        self.assertIn("quote.rejected_security", events)

    def test_audit_chain_detects_tamper(self):
        orch, ctx = build_demo()
        result = orch.run()
        self.assertTrue(ctx["audit"].verify())
        ctx["audit"].records[0].data["part_number"] = "TAMPERED"
        self.assertFalse(ctx["audit"].verify())

    def test_unapproved_supplier_is_denied(self):
        orch, _ = build_demo(supplier_a_approved=False)
        result = orch.run()
        self.assertEqual(result.reason, "NO_FEASIBLE_PLAN")

    def test_runtime_messages_validate_common_envelope(self):
        orch, ctx = build_demo()
        result = orch.run()
        self.assertEqual(result.status, "CLOSED")
        self.assertGreaterEqual(len(ctx["bus"].messages), 8)
        for message in ctx["bus"].messages:
            ctx["schemas"].validate("common-envelope.schema.json", message)

    def test_invalid_domain_schema_is_rejected(self):
        orch, ctx = build_demo()
        with self.assertRaises(Exception):
            ctx["schemas"].validate("rfq.schema.json", {"rfq_id": "RFQ-X", "quantity": -1})


if __name__ == "__main__":
    unittest.main()

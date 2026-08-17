# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import unittest
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

D=Path(__file__).resolve().parents[1]/"distributed"
sys.path.insert(0,str(D))
try:
    from policy_service import evaluate
finally:
    sys.path.pop(0)


def future():
    return (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat().replace('+00:00','Z')


def base():
    return {
        "quote": {"supplier_id":"supplier-a","origin_id":"o-a","part_number":"6205-2RS","offered_quantity":2,"currency":"CNY","unit_price":320,"goods_cost":640,"prep_hours":1,"quote_valid_until":future(),"approved_supplier":True},
        "transport": {"origin_id":"o-a","destination_id":"plant-a","currency":"CNY","transport_cost":400,"transit_hours":5},
        "constraints": {"part_number":"6205-2RS","quantity":2,"destination_id":"plant-a","currency":"CNY","deadline_hours":8,"max_total_cost":2000,"auto_approval_limit":5000},
        "trusted_supplier": {"agent_id":"supplier-a","approved":True},
    }


class PolicyHardeningTests(unittest.TestCase):
    def test_happy_semantic_plan(self):
        self.assertEqual(evaluate(base())["decision"],"ACCEPT")

    def test_currency_mismatch_rejected(self):
        p=base();p["quote"]["currency"]="USD"
        r=evaluate(p);self.assertEqual(r["decision"],"REJECT");self.assertIn("CURRENCY_MISMATCH",r["reason_codes"])

    def test_wrong_part_and_destination_rejected(self):
        p=base();p["quote"]["part_number"]="WRONG";p["transport"]["destination_id"]="plant-b"
        r=evaluate(p);self.assertIn("PART_NUMBER_MISMATCH",r["reason_codes"]);self.assertIn("DESTINATION_MISMATCH",r["reason_codes"])

    def test_negative_or_nonfinite_values_rejected(self):
        p=base();p["transport"]["transport_cost"]=-100
        r=evaluate(p);self.assertIn("INVALID_NUMERIC_VALUE",r["reason_codes"])
        p=base();p["quote"]["unit_price"]=float("nan")
        r=evaluate(p);self.assertIn("INVALID_NUMERIC_VALUE",r["reason_codes"])

    def test_supplier_self_approval_does_not_override_trusted_registry(self):
        p=base();p["quote"]["approved_supplier"]=True;p["trusted_supplier"]["approved"]=False
        r=evaluate(p);self.assertIn("SUPPLIER_NOT_APPROVED",r["reason_codes"])

    def test_goods_cost_is_recomputed_not_trusted(self):
        p=base();p["quote"]["unit_price"]=320;p["quote"]["goods_cost"]=1
        r=evaluate(p);self.assertEqual(r["decision"],"REJECT");self.assertIn("GOODS_COST_MISMATCH",r["reason_codes"]);self.assertEqual(r["calculated"]["total_cost"],1040.0)

    def test_absolute_deadline_does_not_reset(self):
        p=base();p["constraints"]["required_delivery_at"]=(datetime.now(timezone.utc)+timedelta(hours=2)).isoformat().replace('+00:00','Z')
        r=evaluate(p);self.assertEqual(r["decision"],"REJECT");self.assertIn("DEADLINE_MISSED",r["reason_codes"])


if __name__=='__main__':unittest.main(verbosity=2)

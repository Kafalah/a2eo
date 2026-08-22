# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from bindings.aip import AIPTrustContext, TrustedACS, bind_aip_enterprise_authority
from governance.operation import CanonicalOperation
from connectors.fake import InMemoryProcurementConnector
from hosted.store import EffectConflict, Store
from reliability.delegated_execution import DelegatedExecutionDenied, create_purchase_order_with_aip_trust

AIC = "1.2.156.3088.1.1.34C2.478BDF.3GF546.0JU4"


def trust() -> AIPTrustContext:
    acs = TrustedACS.from_document({
        "aic": AIC, "active": True, "protocolVersion": "02.01", "name": "采购智能体",
        "entityUserId": "factory-a-procurement", "securitySchemes": {"mtls": {"type": "mutualTLS"}},
        "skills": [{"id": "purchase_order.create"}],
    }, source="registry")
    return AIPTrustContext(
        authenticated_aic=AIC, message_sender_id=AIC, identity_verified=True,
        authentication_method="CAI/mTLS", cai_uri=f"a2eo-cai://{AIC}",
        transport_security="TLS1.3+mTLS", acs=acs,
    )


class AIPTrustContextV045Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(f"{self.tmp.name}/a2eo.sqlite")
        self.store.put_delegation({
            "grant_id": "grant-cn-procurement",
            "tenant_id": "tenant-cn",
            "issuer_principal": "采购主管:zhang-san",
            "delegate_agent_id": AIC,
            "allowed_actions": ["purchase_order.create"],
            "resource_prefixes": ["cn/factory-a/"],
            "max_amount": 100000,
            "currency": "CNY",
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
        })

    def tearDown(self):
        self.tmp.cleanup()

    def _working_task(self):
        task, _ = self.store.create_task("tenant-cn", {"intent": "创建采购单"}, "idem-cn-001")
        claimed = self.store.claim_next("worker-cn", lease_seconds=60)
        self.assertIsNotNone(claimed)
        return claimed

    def _operation(self, *, task_id=None, tenant_id="tenant-cn", resource_id="cn/factory-a/PO/001", amount=5000, currency="CNY", payload=None):
        if task_id is None:
            task, _ = self.store.create_task(tenant_id, {"intent": "绑定授权"}, f"idem-bind-{resource_id}")
            task_id = task["task_id"]
        return CanonicalOperation.build(
            self.store, task_id=task_id, tenant_id=tenant_id, action="purchase_order.create",
            resource_id=resource_id, amount=amount, currency=currency,
            payload=payload or {"supplier": "供应商A", "amount": amount, "currency": currency},
        )

    def test_authority_evidence_keeps_capability_separate_from_authority(self):
        operation = self._operation()
        ctx = bind_aip_enterprise_authority(
            self.store, delegation_ref="grant-cn-procurement", trust_context=trust(), operation=operation,
        )
        ev = ctx.evidence()
        self.assertTrue(ev["authorization"]["allowed"])
        self.assertFalse(ev["authorization"]["capability_is_authority"])
        self.assertEqual(ev["delegation"]["issuer_principal"], "采购主管:zhang-san")
        self.assertEqual(ev["trust"]["principal_id"], AIC)
        self.assertEqual(len(ev["evidence_hash"]), 64)

    def test_missing_server_side_grant_denies_even_when_acs_has_skill(self):
        operation = self._operation(resource_id="cn/factory-a/PO/missing", amount=100, payload={"amount": 100, "currency": "CNY"})
        ctx = bind_aip_enterprise_authority(
            self.store, delegation_ref="missing", trust_context=trust(), operation=operation,
        )
        self.assertFalse(ctx.decision.allowed)
        self.assertEqual(ctx.decision.code, "DELEGATION_NOT_FOUND")

    def test_trust_and_authorization_are_persisted_with_effect(self):
        task = self._working_task()
        effect = asyncio.run(create_purchase_order_with_aip_trust(
            store=self.store, connector=InMemoryProcurementConnector(), task_id=task["task_id"],
            worker_id="worker-cn", lease_token=task["lease_token"], delegation_ref="grant-cn-procurement",
            tenant_id="tenant-cn", trust_context=trust(), resource_id="cn/factory-a/PO/001",
            amount=5000, currency="CNY", payload={"supplier": "供应商A", "amount": 5000, "currency": "CNY"},
        ))
        self.assertEqual(effect["status"], "COMPLETED")
        ec = effect["execution_context"]
        self.assertEqual(ec["trust"]["principal_id"], AIC)
        self.assertEqual(ec["delegation"]["issuer_principal"], "采购主管:zhang-san")
        self.assertTrue(ec["authorization"]["allowed"])
        self.assertEqual(len(effect["execution_context_hash"]), 64)
        self.assertEqual(len(ec["evidence_hash"]), 64)
        self.assertEqual(effect["request"]["payload"], {"supplier": "供应商A", "amount": 5000, "currency": "CNY"})
        self.assertEqual(effect["request"]["tenant_id"], "tenant-cn")
        self.assertEqual(ec["authorization"]["canonical_operation_hash"], ec["canonical_operation"]["operation_hash"])
        self.assertEqual(ec["canonical_operation"]["payload"], effect["request"]["payload"])

    def test_event_chain_records_trust_binding_and_authorization(self):
        task = self._working_task()
        asyncio.run(create_purchase_order_with_aip_trust(
            store=self.store, connector=InMemoryProcurementConnector(), task_id=task["task_id"],
            worker_id="worker-cn", lease_token=task["lease_token"], delegation_ref="grant-cn-procurement",
            tenant_id="tenant-cn", trust_context=trust(), resource_id="cn/factory-a/PO/002",
            amount=100, currency="CNY", payload={"amount": 100},
        ))
        events = self.store.events(task["task_id"])
        types = [e["type"] for e in events]
        self.assertIn("aip.trust_context.bound", types)
        self.assertIn("authorization.decision", types)
        self.assertIn("effect.reserved", types)
        self.assertIn("effect.completed", types)
        self.assertTrue(self.store.verify_event_chain(task["task_id"]))

    def test_denied_authority_never_reserves_external_effect(self):
        task = self._working_task()
        with self.assertRaises(DelegatedExecutionDenied):
            asyncio.run(create_purchase_order_with_aip_trust(
                store=self.store, connector=InMemoryProcurementConnector(), task_id=task["task_id"],
                worker_id="worker-cn", lease_token=task["lease_token"], delegation_ref="missing",
                tenant_id="tenant-cn", trust_context=trust(), resource_id="cn/factory-a/PO/003",
                amount=100, currency="CNY", payload={"amount": 100},
            ))
        self.assertEqual(self.store.list_effects(task["task_id"]), [])

    def test_effect_key_cannot_be_replayed_under_different_authority_context(self):
        task = self._working_task()
        key = f"{task['task_id']}:purchase_order.create:cn/factory-a/PO/004"
        self.store.reserve_effect(task["task_id"], key, "purchase_order.create", {"x": 1}, {"principal": "A"})
        with self.assertRaises(EffectConflict):
            self.store.reserve_effect(task["task_id"], key, "purchase_order.create", {"x": 1}, {"principal": "B"})


    def test_task_authority_tenant_mismatch_fails_before_authorization(self):
        task, _ = self.store.create_task("tenant-other", {"intent": "跨租户"}, "idem-cross-task")
        with self.assertRaisesRegex(Exception, "TASK_TENANT_MISMATCH"):
            CanonicalOperation.build(
                self.store, task_id=task["task_id"], tenant_id="tenant-cn", action="purchase_order.create",
                resource_id="cn/factory-a/PO/X", amount=100, currency="CNY", payload={"amount": 100, "currency": "CNY"},
            )

    def test_delegation_tenant_must_match_task_and_authority_tenant(self):
        task, _ = self.store.create_task("tenant-other", {"intent": "跨租户委托"}, "idem-cross-delegation")
        operation = CanonicalOperation.build(
            self.store, task_id=task["task_id"], tenant_id="tenant-other", action="purchase_order.create",
            resource_id="cn/factory-a/PO/X2", amount=100, currency="CNY", payload={"amount": 100, "currency": "CNY"},
        )
        ctx = bind_aip_enterprise_authority(
            self.store, delegation_ref="grant-cn-procurement", trust_context=trust(), operation=operation,
        )
        self.assertFalse(ctx.decision.allowed)
        self.assertEqual(ctx.decision.code, "DELEGATION_TENANT_MISMATCH")

    def test_execution_context_cannot_be_downgraded_to_none_on_replay(self):
        task = self._working_task()
        key = f"{task['task_id']}:purchase_order.create:cn/factory-a/PO/DOWNGRADE"
        request = {"schema": "a2eo.canonical-operation.v0.4.5", "payload": {"x": 1}}
        self.store.reserve_effect(task["task_id"], key, "purchase_order.create", request, {"authority": "bound"})
        with self.assertRaisesRegex(EffectConflict, "downgrade"):
            self.store.reserve_effect(task["task_id"], key, "purchase_order.create", request, None)

    def test_non_finite_negative_and_money_mismatch_are_rejected(self):
        task, _ = self.store.create_task("tenant-cn", {"intent": "金额验证"}, "idem-money-validation")
        cases = [
            ({"amount": float("nan"), "currency": "CNY"}, float("nan"), "CNY"),
            ({"amount": float("inf"), "currency": "CNY"}, float("inf"), "CNY"),
            ({"amount": -1, "currency": "CNY"}, -1, "CNY"),
            ({"amount": 100, "currency": "USD"}, 100, "CNY"),
        ]
        for idx, (payload, amount, currency) in enumerate(cases):
            with self.subTest(idx=idx):
                with self.assertRaises(Exception):
                    CanonicalOperation.build(
                        self.store, task_id=task["task_id"], tenant_id="tenant-cn", action="purchase_order.create",
                        resource_id=f"cn/factory-a/PO/M{idx}", amount=amount, currency=currency, payload=payload,
                    )

    def test_cai_reference_uri_is_explicitly_a2eo_experimental(self):
        t = trust()
        meta = t.audit_metadata()
        self.assertTrue(meta["cai_uri"].startswith("a2eo-cai://"))
        self.assertEqual(meta["cai_uri_semantics"], "a2eo-experimental-reference-not-acps-standard")

    def test_evidence_does_not_include_credentials_or_private_key_material(self):
        operation = self._operation(resource_id="cn/factory-a/PO/005", amount=100, payload={"amount": 100, "currency": "CNY"})
        ctx = bind_aip_enterprise_authority(
            self.store, delegation_ref="grant-cn-procurement", trust_context=trust(), operation=operation,
        )
        blob = repr(ctx.evidence()).lower()
        for forbidden in ("private_key", "client_secret", "access_token", "certificate_pem"):
            self.assertNotIn(forbidden, blob)


if __name__ == "__main__":
    unittest.main(verbosity=2)

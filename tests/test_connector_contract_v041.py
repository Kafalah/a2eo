# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from connectors.capabilities import ConnectorCapabilities, mutation_safety_mode
from connectors.contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult
from connectors.sandbox import InMemoryEnterpriseSandboxConnector
from connectors.sdk import EnterpriseConnectorBase, descriptor_from_contract
from connectors.spi import ConnectorContractError, ConnectorDescriptor, require_descriptor
from hosted.store import Store
from reliability.connector_runtime import execute_live_connector_effect, reconcile_connector_effect
from reliability.effects import AmbiguousSideEffect, DefinitiveNoEffect


SAFE = ConnectorCapabilities(True, True, True, True)
LOOKUP_ONLY = ConnectorCapabilities(False, True, False, False)
AUTHORITATIVE_ABSENCE = ConnectorCapabilities(False, True, False, False, True)
NO_RECOVERY = ConnectorCapabilities(False, False, False, False)


class RetryClaimingUnsafeConnector(EnterpriseConnectorBase):
    def __init__(self):
        self.calls = 0
        self.descriptor = ConnectorDescriptor(
            "mixed", "ERP", frozenset({"purchase_order.create", "goods_receipt.record"}),
            operation_contracts={
                "purchase_order.create": NO_RECOVERY,
                "goods_receipt.record": SAFE,
            },
        )

    async def execute(self, *, operation, effect_key, payload):
        self.calls += 1
        return ConnectorResult(
            ConnectorOutcome.COMPLETED,
            external_ref="EXT-1",
            data=payload,
            retry_safe=True,  # untrusted response claim; runtime must ignore it
        )


class RejectingConnector(EnterpriseConnectorBase):
    def __init__(self):
        self.calls = 0
        self.descriptor = ConnectorDescriptor(
            "rejecting", "ERP", frozenset({"purchase_order.create"}),
            operation_contracts={"purchase_order.create": NO_RECOVERY},
        )

    async def execute(self, *, operation, effect_key, payload):
        self.calls += 1
        return ConnectorResult(
            ConnectorOutcome.REJECTED,
            data={"code": "CREDIT_HOLD", "reason": "supplier account is blocked"},
        )


class ConnectorContractV041Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(f"{self.tmp.name}/db.sqlite")
        task, _ = self.store.create_task("tenant-a", {"job": "v041"}, None)
        self.task_id = task["task_id"]
        self.claim = self.store.claim_next("worker-a", lease_seconds=60)

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def test_per_operation_contract_prevents_capability_bleed(self):
        d = RetryClaimingUnsafeConnector().descriptor
        self.assertFalse(d.safety_for("purchase_order.create").supports_stable_idempotency_key)
        self.assertTrue(d.safety_for("goods_receipt.record").supports_stable_idempotency_key)

    def test_missing_operation_contract_fails_closed(self):
        class Holder:
            descriptor = ConnectorDescriptor(
                "bad", "ERP", frozenset({"a", "b"}), operation_contracts={"a": SAFE}
            )
        with self.assertRaises(ConnectorContractError):
            require_descriptor(Holder())

        class LegacyMultiOperationHolder:
            descriptor = ConnectorDescriptor(
                "legacy-bad", "ERP", frozenset({"a", "b"}), capabilities=SAFE
            )
        with self.assertRaises(ConnectorContractError):
            require_descriptor(LegacyMultiOperationHolder())

        class FutureContractHolder:
            descriptor = ConnectorDescriptor(
                "future", "ERP", frozenset({"a"}), operation_contracts={"a": SAFE}, contract_version="9.9"
            )
        with self.assertRaises(ConnectorContractError):
            require_descriptor(FutureContractHolder())

        class UnknownSystemHolder:
            descriptor = ConnectorDescriptor(
                "bad-system", "MAGIC", frozenset({"a"}), operation_contracts={"a": SAFE}
            )
        with self.assertRaises(ConnectorContractError):
            require_descriptor(UnknownSystemHolder())

    def test_not_found_proof_requires_lookup(self):
        with self.assertRaises(ValueError):
            ConnectorCapabilities(False, False, False, False, True).validate()

    def test_machine_contract_roundtrip(self):
        d = ConnectorDescriptor(
            "erp-1", "ERP", frozenset({"purchase_order.create", "purchase_order.cancel"}),
            operation_contracts={
                "purchase_order.create": SAFE,
                "purchase_order.cancel": LOOKUP_ONLY,
            },
        )
        encoded = d.to_contract_dict()
        parsed = descriptor_from_contract(encoded)
        self.assertEqual(parsed.to_contract_dict(), encoded)

        extra = dict(encoded)
        extra["untrusted_extension"] = True
        with self.assertRaises(ConnectorContractError):
            descriptor_from_contract(extra)
        bad_id = dict(encoded)
        bad_id["connector_id"] = 123
        with self.assertRaises(ConnectorContractError):
            descriptor_from_contract(bad_id)
        bad_flag = json.loads(json.dumps(encoded))
        bad_flag["operation_contracts"]["purchase_order.create"]["vendor_claim"] = True
        with self.assertRaises(ConnectorContractError):
            descriptor_from_contract(bad_flag)

    def test_schema_rejects_absence_proof_without_lookup(self):
        schema = json.loads(Path("schemas/connector-contract.schema.json").read_text())
        validator = Draft202012Validator(schema)
        candidate = ConnectorDescriptor(
            "erp-1", "ERP", frozenset({"purchase_order.create"}),
            operation_contracts={"purchase_order.create": SAFE},
        ).to_contract_dict()
        candidate["operation_contracts"]["purchase_order.create"]["supports_lookup_by_effect_key"] = False
        candidate["operation_contracts"]["purchase_order.create"]["not_found_proves_no_effect"] = True
        self.assertTrue(list(validator.iter_errors(candidate)))

    async def test_response_retry_safe_cannot_upgrade_operation_contract(self):
        connector = RetryClaimingUnsafeConnector()
        key = "effect-no-replay"
        payload = {"po": 1}
        self.store.reserve_effect(self.task_id, key, "purchase_order.create", payload)
        with self.assertRaises(AmbiguousSideEffect):
            await execute_live_connector_effect(
                store=self.store,
                task_id=self.task_id,
                worker_id="worker-a",
                lease_token=self.claim["lease_token"],
                connector=connector,
                operation="purchase_order.create",
                effect_key=key,
                payload=payload,
            )
        self.assertEqual(connector.calls, 0)

    async def test_definitive_rejection_closes_effect_failed(self):
        connector = RejectingConnector()
        key = "effect-rejected"
        with self.assertRaises(DefinitiveNoEffect):
            await execute_live_connector_effect(
                store=self.store,
                task_id=self.task_id,
                worker_id="worker-a",
                lease_token=self.claim["lease_token"],
                connector=connector,
                operation="purchase_order.create",
                effect_key=key,
                payload={"amount": 100},
            )
        self.assertEqual(connector.calls, 1)
        self.assertEqual(self.store.get_effect(self.task_id, key)["status"], "FAILED")

        task2, _ = self.store.create_task("tenant-a", {"job": "lease-reject"}, None)
        claim2 = self.store.claim_next("worker-b", lease_seconds=60)
        task2_id = task2["task_id"]

        class LeaseLosingRejector(RejectingConnector):
            async def execute(inner_self, *, operation, effect_key, payload):
                inner_self.calls += 1
                with self.store.conn() as c:
                    c.execute(
                        "UPDATE tasks SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id=?",
                        (task2_id,),
                    )
                return ConnectorResult(
                    ConnectorOutcome.REJECTED,
                    data={"code": "REJECTED_AFTER_DELAY", "reason": "no effect"},
                )

        key2 = "effect-rejected-stale"
        stale = LeaseLosingRejector()
        from hosted.store import LeaseLost
        with self.assertRaises(LeaseLost):
            await execute_live_connector_effect(
                store=self.store,
                task_id=task2_id,
                worker_id="worker-b",
                lease_token=claim2["lease_token"],
                connector=stale,
                operation="purchase_order.create",
                effect_key=key2,
                payload={"amount": 101},
            )
        self.assertEqual(self.store.get_effect(task2_id, key2)["status"], "RESERVED")

    async def test_authoritative_absence_allows_non_idempotent_retry(self):
        connector = InMemoryEnterpriseSandboxConnector(
            operations={"purchase_order.create"},
            operation_capabilities={"purchase_order.create": AUTHORITATIVE_ABSENCE},
        )
        key = "effect-absence-proved"
        self.store.reserve_effect(self.task_id, key, "purchase_order.create", {"amount": 10})
        result = await reconcile_connector_effect(
            store=self.store,
            task_id=self.task_id,
            connector=connector,
            operation="purchase_order.create",
            effect_key=key,
        )
        self.assertEqual(result.outcome, "RETRY_ALLOWED")
        self.assertIsNone(result.intervention)
        self.assertEqual(mutation_safety_mode(AUTHORITATIVE_ABSENCE), "RECONCILE_THEN_RETRY_IF_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()

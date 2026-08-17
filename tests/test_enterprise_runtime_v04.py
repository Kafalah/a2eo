# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest

from connectors.capabilities import ConnectorCapabilities
from connectors.sandbox import InMemoryEnterpriseSandboxConnector
from hosted.store import Store
from reliability.connector_runtime import reconcile_connector_effect, shadow_execute_connector


class EnterpriseRuntimeV04Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(f"{self.tmp.name}/db.sqlite")
        self.task, _ = self.store.create_task("tenant-a", {"job": "enterprise"}, "idem-enterprise-v04")
        self.claim = self.store.claim_next("worker-1", lease_seconds=60)

    async def asyncTearDown(self):
        self.tmp.cleanup()

    async def test_shadow_mode_calls_only_dry_run(self):
        c = InMemoryEnterpriseSandboxConnector()
        result = await shadow_execute_connector(
            store=self.store, task_id=self.claim["task_id"], worker_id="worker-1",
            lease_token=self.claim["lease_token"], connector=c, operation="purchase_order.create",
            effect_key="shadow-1", payload={"amount": 100},
        )
        self.assertTrue(result.dry_run_performed)
        self.assertEqual(c.by_key, {})
        self.assertEqual(len(c.dry_runs), 1)

    async def test_shadow_mode_without_dry_run_is_proposal_only(self):
        cap = ConnectorCapabilities(True, True, True, False)
        c = InMemoryEnterpriseSandboxConnector(capabilities=cap)
        result = await shadow_execute_connector(
            store=self.store, task_id=self.claim["task_id"], worker_id="worker-1",
            lease_token=self.claim["lease_token"], connector=c, operation="purchase_order.create",
            effect_key="shadow-2", payload={"amount": 100},
        )
        self.assertFalse(result.dry_run_performed)
        self.assertEqual(c.by_key, {})
        self.assertEqual(c.dry_runs, [])
        self.assertTrue(result.evidence["data"]["proposal_only"])

    async def test_reconciliation_found_confirms_local_effect(self):
        c = InMemoryEnterpriseSandboxConnector()
        remote = await c.execute(operation="purchase_order.create", effect_key="effect-found", payload={"amount": 100})
        self.store.reserve_effect(self.claim["task_id"], "effect-found", "purchase_order.create", {"amount": 100})
        decision = await reconcile_connector_effect(
            store=self.store, task_id=self.claim["task_id"], connector=c,
            operation="purchase_order.create", effect_key="effect-found",
        )
        self.assertEqual(decision.outcome, "CONFIRMED")
        self.assertEqual(decision.effect["external_ref"], remote.external_ref)

    async def test_reconciliation_not_found_with_stable_key_allows_retry(self):
        c = InMemoryEnterpriseSandboxConnector()
        self.store.reserve_effect(self.claim["task_id"], "effect-missing", "purchase_order.create", {"amount": 100})
        decision = await reconcile_connector_effect(
            store=self.store, task_id=self.claim["task_id"], connector=c,
            operation="purchase_order.create", effect_key="effect-missing",
        )
        self.assertEqual(decision.outcome, "RETRY_ALLOWED")

    async def test_reconciliation_without_lookup_requires_manual_review(self):
        cap = ConnectorCapabilities(True, False, False, False)
        c = InMemoryEnterpriseSandboxConnector(capabilities=cap)
        self.store.reserve_effect(self.claim["task_id"], "effect-unknown", "purchase_order.create", {"amount": 100})
        decision = await reconcile_connector_effect(
            store=self.store, task_id=self.claim["task_id"], connector=c,
            operation="purchase_order.create", effect_key="effect-unknown",
        )
        self.assertEqual(decision.outcome, "MANUAL_REVIEW")


if __name__ == "__main__":
    unittest.main()

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from connectors.capabilities import ConnectorCapabilities
from connectors.contracts import ConnectorOutcome, ConnectorResult
from connectors.spi import ConnectorContractError
from hosted.store import Store
from governance.operation import CanonicalOperation
from reliability.delegated_execution import create_purchase_order_with_delegation
from reliability.effects import AmbiguousSideEffect


class UnsafeProcurementConnector:
    capabilities = ConnectorCapabilities(False, True, False, False)
    def __init__(self): self.calls = 0
    async def create_purchase_order(self, *, effect_key, payload):
        self.calls += 1
        return ConnectorResult(ConnectorOutcome.COMPLETED, external_ref="UNSAFE-1", data=payload, retry_safe=False)


class MissingCapabilitiesConnector:
    def __init__(self): self.calls = 0
    async def create_purchase_order(self, *, effect_key, payload):
        self.calls += 1
        return ConnectorResult(ConnectorOutcome.COMPLETED, external_ref="OLD-1", data=payload, retry_safe=False)


class ConnectorReplayRegressionV04Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(f"{self.tmp.name}/db.sqlite")
        _, _ = self.store.create_task("tenant-a", {"job": "regression"}, "idem-replay-v04")
        self.task = self.store.claim_next("worker-1", lease_seconds=60)
        self.store.put_delegation({
            "grant_id": "grant-1", "tenant_id": "tenant-a", "issuer_principal": "manager-1",
            "delegate_agent_id": "factory-agent", "allowed_actions": ["purchase_order.create"],
            "resource_prefixes": ["plant-a/"], "max_amount": 5000, "currency": "CNY",
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
        })

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def kwargs(self, connector, resource_id="plant-a/PO/001"):
        return dict(
            store=self.store, connector=connector, task_id=self.task["task_id"], worker_id="worker-1",
            lease_token=self.task["lease_token"], delegation_ref="grant-1", tenant_id="tenant-a",
            delegate_agent_id="factory-agent", resource_id=resource_id, amount=100, currency="CNY",
            payload={"part": "6205", "qty": 1},
        )

    async def test_reserved_effect_is_not_blindly_replayed_when_stable_idempotency_is_false(self):
        c = UnsafeProcurementConnector()
        resource = "plant-a/PO/001"
        effect_key = f'{self.task["task_id"]}:purchase_order.create:{resource}'
        operation = CanonicalOperation.build(
            self.store, task_id=self.task["task_id"], tenant_id="tenant-a", action="purchase_order.create",
            resource_id=resource, amount=100, currency="CNY", payload={"part": "6205", "qty": 1},
        )
        self.store.reserve_effect(self.task["task_id"], effect_key, "purchase_order.create", operation.document())
        with self.assertRaises(AmbiguousSideEffect):
            await create_purchase_order_with_delegation(**self.kwargs(c, resource))
        self.assertEqual(c.calls, 0)

    async def test_missing_capabilities_never_reaches_external_connector(self):
        c = MissingCapabilitiesConnector()
        with self.assertRaises(ConnectorContractError):
            await create_purchase_order_with_delegation(**self.kwargs(c, "plant-a/PO/002"))
        self.assertEqual(c.calls, 0)


if __name__ == "__main__":
    unittest.main()

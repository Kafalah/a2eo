# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest

from connectors.capabilities import ConnectorCapabilities, compensation_safety_mode
from connectors.sandbox import InMemoryEnterpriseSandboxConnector
from hosted.store import LeaseLost, Store
from reliability.connector_runtime import (
    compensation_effect_key,
    execute_connector_compensation,
    execute_live_connector_effect,
    reconcile_connector_compensation,
    resolve_connector_compensation_manually,
)
from reliability.effects import AmbiguousSideEffect
from reliability.manual_control import (
    MANUAL_EFFECT_RESOLUTION_ACTION,
    ManualResolution,
    TrustedHumanAuthority,
    require_manual_intervention,
    resolve_reserved_effect_manually,
)


COMP_SAFE = ConnectorCapabilities(
    supports_stable_idempotency_key=True,
    supports_lookup_by_effect_key=True,
    supports_compensation=True,
    supports_dry_run=True,
    compensation_supports_stable_idempotency_key=True,
    compensation_supports_lookup_by_effect_key=True,
    compensation_not_found_proves_no_effect=True,
)
COMP_LOOKUP_WEAK = ConnectorCapabilities(
    True, True, True, True,
    compensation_supports_stable_idempotency_key=False,
    compensation_supports_lookup_by_effect_key=True,
    compensation_not_found_proves_no_effect=False,
)
COMP_LOOKUP_STRONG = ConnectorCapabilities(
    True, True, True, True,
    compensation_supports_stable_idempotency_key=False,
    compensation_supports_lookup_by_effect_key=True,
    compensation_not_found_proves_no_effect=True,
)


class CountingSandbox(InMemoryEnterpriseSandboxConnector):
    def __init__(self, cap: ConnectorCapabilities):
        super().__init__(
            operations={"purchase_order.create"},
            operation_capabilities={"purchase_order.create": cap},
        )
        self.compensation_calls = 0

    async def compensate(self, **kwargs):
        self.compensation_calls += 1
        return await super().compensate(**kwargs)


class CompensationEffectV042Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="a2eo-comp-")
        self.store = Store(f"{self.tmp.name}/db.sqlite")
        task, _ = self.store.create_task("tenant-a", {"job": "compensation"}, None)
        self.task_id = task["task_id"]
        self.claim = self.store.claim_next("worker-a", lease_seconds=60)

    async def asyncTearDown(self):
        self.tmp.cleanup()

    async def create_source(self, connector, key="po-create-1"):
        await execute_live_connector_effect(
            store=self.store,
            task_id=self.task_id,
            worker_id="worker-a",
            lease_token=self.claim["lease_token"],
            connector=connector,
            operation="purchase_order.create",
            effect_key=key,
            payload={"po": 1},
        )
        return key

    async def test_compensation_is_first_class_effect_and_replay_is_idempotent(self):
        connector = CountingSandbox(COMP_SAFE)
        source_key = await self.create_source(connector)
        first = await execute_connector_compensation(
            store=self.store,
            task_id=self.task_id,
            worker_id="worker-a",
            lease_token=self.claim["lease_token"],
            connector=connector,
            operation="purchase_order.create",
            source_effect_key=source_key,
            reason="cancel requested",
        )
        second = await execute_connector_compensation(
            store=self.store,
            task_id=self.task_id,
            worker_id="worker-a",
            lease_token=self.claim["lease_token"],
            connector=connector,
            operation="purchase_order.create",
            source_effect_key=source_key,
            reason="cancel requested",
        )
        self.assertEqual(connector.compensation_calls, 1)
        self.assertEqual(first.source_effect["status"], "COMPENSATED")
        self.assertEqual(first.compensation_effect["status"], "COMPLETED")
        self.assertEqual(second.source_effect["status"], "COMPENSATED")
        self.assertEqual(len(self.store.list_effects(self.task_id)), 2)

    async def test_completed_compensation_replay_rejects_changed_intent_or_key(self):
        connector = CountingSandbox(COMP_SAFE)
        source_key = await self.create_source(connector)
        await execute_connector_compensation(
            store=self.store,
            task_id=self.task_id,
            worker_id="worker-a",
            lease_token=self.claim["lease_token"],
            connector=connector,
            operation="purchase_order.create",
            source_effect_key=source_key,
            reason="cancel requested",
            payload={"ticket": "A"},
        )
        with self.assertRaisesRegex(ValueError, "intent differs"):
            await execute_connector_compensation(
                store=self.store,
                task_id=self.task_id,
                worker_id="worker-a",
                lease_token=self.claim["lease_token"],
                connector=connector,
                operation="purchase_order.create",
                source_effect_key=source_key,
                reason="different reason",
                payload={"ticket": "A"},
            )
        with self.assertRaisesRegex(ValueError, "key forking is forbidden"):
            await execute_connector_compensation(
                store=self.store,
                task_id=self.task_id,
                worker_id="worker-a",
                lease_token=self.claim["lease_token"],
                connector=connector,
                operation="purchase_order.create",
                source_effect_key=source_key,
                reason="cancel requested",
                payload={"ticket": "A"},
                compensation_key="other-comp-key",
            )
        self.assertEqual(connector.compensation_calls, 1)

    async def test_reserved_compensation_never_inherits_forward_retry_safety(self):
        connector = CountingSandbox(COMP_LOOKUP_WEAK)
        source_key = await self.create_source(connector)
        key = compensation_effect_key(source_key)
        source = self.store.get_effect(self.task_id, source_key)
        request = {
            "source_effect_key": source_key,
            "source_external_ref": source["external_ref"],
            "reason": "cancel",
            "payload": {},
        }
        self.store.reserve_effect(self.task_id, key, "purchase_order.create.compensate", request)
        with self.assertRaisesRegex(ValueError, "key forking is forbidden"):
            await execute_connector_compensation(
                store=self.store,
                task_id=self.task_id,
                worker_id="worker-a",
                lease_token=self.claim["lease_token"],
                connector=connector,
                operation="purchase_order.create",
                source_effect_key=source_key,
                reason="cancel",
                compensation_key="forked-compensation-key",
            )
        with self.assertRaises(AmbiguousSideEffect):
            await execute_connector_compensation(
                store=self.store,
                task_id=self.task_id,
                worker_id="worker-a",
                lease_token=self.claim["lease_token"],
                connector=connector,
                operation="purchase_order.create",
                source_effect_key=source_key,
                reason="cancel",
            )
        self.assertEqual(connector.compensation_calls, 0)
        self.assertEqual(self.store.get_effect(self.task_id, source_key)["status"], "COMPLETED")

    async def test_compensation_lookup_found_finalizes_parent_without_reinvocation(self):
        connector = CountingSandbox(COMP_LOOKUP_WEAK)
        source_key = await self.create_source(connector)
        source = self.store.get_effect(self.task_id, source_key)
        key = compensation_effect_key(source_key)
        request = {
            "source_effect_key": source_key,
            "source_external_ref": source["external_ref"],
            "reason": "cancel",
            "payload": {},
        }
        self.store.reserve_effect(self.task_id, key, "purchase_order.create.compensate", request)
        await connector.compensate(
            operation="purchase_order.create",
            effect_key=key,
            external_ref=source["external_ref"],
            reason="cancel",
            payload={},
        )
        calls = connector.compensation_calls
        decision = await reconcile_connector_compensation(
            store=self.store,
            task_id=self.task_id,
            connector=connector,
            operation="purchase_order.create",
            source_effect_key=source_key,
        )
        self.assertEqual(decision.outcome, "CONFIRMED")
        self.assertEqual(connector.compensation_calls, calls)
        self.assertEqual(self.store.get_effect(self.task_id, source_key)["status"], "COMPENSATED")

    async def test_weak_compensation_not_found_requires_manual(self):
        connector = CountingSandbox(COMP_LOOKUP_WEAK)
        source_key = await self.create_source(connector)
        source = self.store.get_effect(self.task_id, source_key)
        key = compensation_effect_key(source_key)
        self.store.reserve_effect(
            self.task_id,
            key,
            "purchase_order.create.compensate",
            {
                "source_effect_key": source_key,
                "source_external_ref": source["external_ref"],
                "reason": "cancel",
                "payload": {},
            },
        )
        decision = await reconcile_connector_compensation(
            store=self.store,
            task_id=self.task_id,
            connector=connector,
            operation="purchase_order.create",
            source_effect_key=source_key,
        )
        self.assertEqual(decision.outcome, "MANUAL_REVIEW")
        self.assertEqual(decision.intervention.code, "COMPENSATION_OUTCOME_UNPROVEN")
        self.assertEqual(
            compensation_safety_mode(COMP_LOOKUP_WEAK),
            "RECONCILE_COMPENSATION_FOUND_ONLY_MANUAL_ON_ABSENCE",
        )

    async def test_authoritative_compensation_absence_allows_retry_only_for_compensation(self):
        connector = CountingSandbox(COMP_LOOKUP_STRONG)
        source_key = await self.create_source(connector)
        source = self.store.get_effect(self.task_id, source_key)
        key = compensation_effect_key(source_key)
        self.store.reserve_effect(
            self.task_id,
            key,
            "purchase_order.create.compensate",
            {
                "source_effect_key": source_key,
                "source_external_ref": source["external_ref"],
                "reason": "cancel",
                "payload": {},
            },
        )
        decision = await reconcile_connector_compensation(
            store=self.store,
            task_id=self.task_id,
            connector=connector,
            operation="purchase_order.create",
            source_effect_key=source_key,
        )
        self.assertEqual(decision.outcome, "RETRY_ALLOWED")
        self.assertIsNone(decision.intervention)

    async def test_stale_worker_cannot_finalize_compensation(self):
        outer = self

        class LeaseLosingConnector(CountingSandbox):
            async def compensate(self, **kwargs):
                result = await super().compensate(**kwargs)
                with outer.store.conn() as c:
                    c.execute(
                        "UPDATE tasks SET lease_expires_at='2000-01-01T00:00:00Z' WHERE task_id=?",
                        (outer.task_id,),
                    )
                return result

        connector = LeaseLosingConnector(COMP_SAFE)
        source_key = await self.create_source(connector)
        with self.assertRaises(LeaseLost):
            await execute_connector_compensation(
                store=self.store,
                task_id=self.task_id,
                worker_id="worker-a",
                lease_token=self.claim["lease_token"],
                connector=connector,
                operation="purchase_order.create",
                source_effect_key=source_key,
                reason="cancel",
            )
        key = compensation_effect_key(source_key)
        self.assertEqual(self.store.get_effect(self.task_id, key)["status"], "RESERVED")
        self.assertEqual(self.store.get_effect(self.task_id, source_key)["status"], "COMPLETED")

    async def test_manual_compensation_found_projects_parent_and_records_external_reference(self):
        connector = CountingSandbox(COMP_LOOKUP_WEAK)
        source_key = await self.create_source(connector)
        source = self.store.get_effect(self.task_id, source_key)
        key = compensation_effect_key(source_key)
        self.store.reserve_effect(
            self.task_id,
            key,
            "purchase_order.create.compensate",
            {
                "source_effect_key": source_key,
                "source_external_ref": source["external_ref"],
                "reason": "manual-check",
                "payload": {},
            },
        )
        intervention = require_manual_intervention(
            store=self.store,
            task_id=self.task_id,
            effect_key=key,
            code="COMPENSATION_OUTCOME_UNPROVEN",
            summary="manual check required",
            required_action="verify cancellation",
        )
        authority = TrustedHumanAuthority(
            authenticated_operator_id="operator-1",
            tenant_id="tenant-a",
            allowed_actions=frozenset({MANUAL_EFFECT_RESOLUTION_ACTION}),
            authn_context="mfa:test",
        )
        result = resolve_connector_compensation_manually(
            store=self.store,
            task_id=self.task_id,
            operation="purchase_order.create",
            source_effect_key=source_key,
            authority=authority,
            resolution=ManualResolution.EXTERNAL_EFFECT_FOUND,
            evidence_ref="ticket:COMP-42",
            external_ref="ERP-CANCEL-42",
            intervention_id=intervention.intervention_id,
        )
        self.assertEqual(result.outcome, "CONFIRMED")
        self.assertEqual(self.store.get_effect(self.task_id, source_key)["status"], "COMPENSATED")
        self.assertEqual(self.store.get_effect(self.task_id, key)["external_ref"], "ERP-CANCEL-42")
        resolved = self.store.list_manual_interventions(self.task_id)[0]
        self.assertEqual(resolved["resolution"]["external_ref"], "ERP-CANCEL-42")

    async def test_manual_intervention_is_durable_idempotent_and_unresolved_stays_unknown(self):
        key = "ambiguous-forward"
        self.store.reserve_effect(self.task_id, key, "purchase_order.create", {"amount": 1})
        a = require_manual_intervention(
            store=self.store,
            task_id=self.task_id,
            effect_key=key,
            code="UNKNOWN",
            summary="outcome unknown",
            required_action="inspect ERP",
        )
        b = require_manual_intervention(
            store=self.store,
            task_id=self.task_id,
            effect_key=key,
            code="UNKNOWN",
            summary="outcome unknown",
            required_action="inspect ERP",
        )
        self.assertEqual(a.intervention_id, b.intervention_id)
        authority = TrustedHumanAuthority(
            "ops-1",
            "tenant-a",
            frozenset({MANUAL_EFFECT_RESOLUTION_ACTION}),
            "mfa-session",
        )
        updated = resolve_reserved_effect_manually(
            store=self.store,
            task_id=self.task_id,
            effect_key=key,
            authority=authority,
            resolution=ManualResolution.ABORT_UNRESOLVED,
            evidence_ref="incident-42",
        )
        self.assertEqual(updated["status"], "UNRESOLVED")
        interventions = self.store.list_manual_interventions(self.task_id)
        self.assertEqual(interventions[-1]["status"], "RESOLVED")


if __name__ == "__main__":
    unittest.main()

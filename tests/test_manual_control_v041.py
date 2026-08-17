# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest

from connectors.capabilities import ConnectorCapabilities
from connectors.sandbox import InMemoryEnterpriseSandboxConnector
from hosted.store import Store
from reliability.connector_runtime import reconcile_connector_effect
from reliability.manual_control import (
    MANUAL_EFFECT_RESOLUTION_ACTION,
    ManualResolution,
    TrustedHumanAuthority,
    require_manual_intervention,
    resolve_reserved_effect_manually,
)


class ManualControlV041Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(f"{self.tmp.name}/db.sqlite")
        task, _ = self.store.create_task("tenant-a", {"job": "manual"}, None)
        self.task_id = task["task_id"]

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def reserve(self, key: str = "effect-1"):
        self.store.reserve_effect(self.task_id, key, "purchase_order.create", {"amount": 10})

    def open_intervention(self, key: str = "effect-1"):
        return require_manual_intervention(
            store=self.store,
            task_id=self.task_id,
            effect_key=key,
            code="TEST_MANUAL",
            summary="test intervention",
            required_action="verify external state",
        )

    def authority(self, *, tenant_id: str = "tenant-a", allowed: bool = True):
        return TrustedHumanAuthority(
            authenticated_operator_id="ops-1",
            tenant_id=tenant_id,
            allowed_actions=frozenset({MANUAL_EFFECT_RESOLUTION_ACTION} if allowed else set()),
            authn_context="test-authenticated-session",
        )

    async def test_no_lookup_creates_actionable_manual_intervention(self):
        self.reserve()
        connector = InMemoryEnterpriseSandboxConnector(
            operations={"purchase_order.create"},
            operation_capabilities={
                "purchase_order.create": ConnectorCapabilities(False, False, False, False)
            },
        )
        result = await reconcile_connector_effect(
            store=self.store,
            task_id=self.task_id,
            connector=connector,
            operation="purchase_order.create",
            effect_key="effect-1",
        )
        self.assertEqual(result.outcome, "MANUAL_REVIEW")
        self.assertEqual(result.intervention.code, "LOOKUP_UNAVAILABLE")
        events = self.store.events(self.task_id)
        self.assertIn("human.intervention_required", [e["type"] for e in events])

    def test_manual_found_requires_external_reference(self):
        self.reserve()
        with self.assertRaises(ValueError):
            resolve_reserved_effect_manually(
                store=self.store,
                task_id=self.task_id,
                effect_key="effect-1",
                authority=self.authority(),
                resolution=ManualResolution.EXTERNAL_EFFECT_FOUND,
                evidence_ref="ticket-123",
            )

    def test_manual_found_completes_with_operator_evidence(self):
        self.reserve()
        self.open_intervention()
        effect = resolve_reserved_effect_manually(
            store=self.store,
            task_id=self.task_id,
            effect_key="effect-1",
            authority=self.authority(),
            resolution=ManualResolution.EXTERNAL_EFFECT_FOUND,
            evidence_ref="erp-audit-77",
            external_ref="PO-7788",
            note="verified in ERP audit log",
        )
        self.assertEqual(effect["status"], "COMPLETED")
        self.assertEqual(effect["external_ref"], "PO-7788")
        resolved = [e for e in self.store.events(self.task_id) if e["type"] == "human.intervention_resolved"]
        self.assertEqual(resolved[-1]["detail"]["operator_id"], "ops-1")

    def test_manual_absence_closes_old_effect_instead_of_silent_retry(self):
        self.reserve()
        self.open_intervention()
        effect = resolve_reserved_effect_manually(
            store=self.store,
            task_id=self.task_id,
            effect_key="effect-1",
            authority=TrustedHumanAuthority("ops-2", "tenant-a", frozenset({MANUAL_EFFECT_RESOLUTION_ACTION}), "test-mfa"),
            resolution=ManualResolution.EXTERNAL_EFFECT_NOT_FOUND_ABORT,
            evidence_ref="erp-query-88",
        )
        self.assertEqual(effect["status"], "FAILED")

    def test_manual_resolution_requires_identity_and_evidence(self):
        self.reserve()
        with self.assertRaises(PermissionError):
            resolve_reserved_effect_manually(
                store=self.store,
                task_id=self.task_id,
                effect_key="effect-1",
                authority="ops-claim",  # type: ignore[arg-type] - raw request claim is not authority
                resolution=ManualResolution.ABORT_UNRESOLVED,
                evidence_ref="ticket-1",
            )
        with self.assertRaises(PermissionError):
            resolve_reserved_effect_manually(
                store=self.store,
                task_id=self.task_id,
                effect_key="effect-1",
                authority=self.authority(tenant_id="tenant-b"),
                resolution=ManualResolution.ABORT_UNRESOLVED,
                evidence_ref="ticket-1",
            )
        with self.assertRaises(PermissionError):
            resolve_reserved_effect_manually(
                store=self.store,
                task_id=self.task_id,
                effect_key="effect-1",
                authority=self.authority(allowed=False),
                resolution=ManualResolution.ABORT_UNRESOLVED,
                evidence_ref="ticket-1",
            )
        with self.assertRaises(ValueError):
            resolve_reserved_effect_manually(
                store=self.store,
                task_id=self.task_id,
                effect_key="effect-1",
                authority=self.authority(),
                resolution=ManualResolution.ABORT_UNRESOLVED,
                evidence_ref=" ",
            )



if __name__ == "__main__":
    unittest.main()

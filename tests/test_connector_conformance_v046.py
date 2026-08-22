# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import unittest

from a2eo.conformance import (
    ConnectorConformanceKit,
    ConformanceLevel,
    ConformanceObservation,
    ExpectedBehavior,
    REALITY_FAILURE_MATRIX,
    guarantee_profile_for,
)
from connectors.capabilities import ConnectorCapabilities
from connectors.sandbox import InMemoryEnterpriseSandboxConnector
from connectors.spi import ConnectorDescriptor


class ConnectorConformanceV046Tests(unittest.IsolatedAsyncioTestCase):
    def test_reality_failure_matrix_has_stable_unique_vectors(self):
        ids = [v.vector_id for v in REALITY_FAILURE_MATRIX]
        self.assertEqual(len(ids), 20)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("CF-004", ids)
        self.assertIn("CF-020", ids)

    def test_profile_levels_are_derived_not_declared(self):
        l0 = InMemoryEnterpriseSandboxConnector(
            operations={"purchase_order.create"},
            capabilities=ConnectorCapabilities(False, False, False, False),
        )
        l1 = InMemoryEnterpriseSandboxConnector(
            operations={"purchase_order.create"},
            capabilities=ConnectorCapabilities(False, True, False, False),
        )
        l2 = InMemoryEnterpriseSandboxConnector(
            operations={"purchase_order.create"},
            capabilities=ConnectorCapabilities(True, True, False, False),
        )
        l3 = InMemoryEnterpriseSandboxConnector(
            operations={"purchase_order.create"},
            capabilities=ConnectorCapabilities(True, True, True, False),
        )
        self.assertEqual(guarantee_profile_for(l0, "purchase_order.create").conformance_level, ConformanceLevel.L0_MANUAL)
        self.assertEqual(guarantee_profile_for(l1, "purchase_order.create").conformance_level, ConformanceLevel.L1_RECONCILABLE)
        self.assertEqual(guarantee_profile_for(l2, "purchase_order.create").conformance_level, ConformanceLevel.L2_REPLAY_SAFE)
        self.assertEqual(guarantee_profile_for(l3, "purchase_order.create").conformance_level, ConformanceLevel.L3_RECOVERABLE)

    def test_v2_machine_contract_contains_readable_guarantee_profile(self):
        c = InMemoryEnterpriseSandboxConnector(operations={"purchase_order.create"})
        contract = c.descriptor.to_contract_dict()
        self.assertEqual(contract["contract_version"], "0.4.6")
        profile = contract["guarantee_profiles"]["purchase_order.create"]
        self.assertEqual(profile["idempotency"], "STABLE_EFFECT_KEY")
        self.assertEqual(profile["conformance_level"], "L3_RECOVERABLE")

    def test_legacy_contract_can_still_be_emitted(self):
        cap = ConnectorCapabilities(True, True, False, False)
        d = ConnectorDescriptor(
            "legacy-demo", "ERP", frozenset({"purchase_order.create"}),
            operation_contracts={"purchase_order.create": cap}, contract_version="0.4.2",
        )
        encoded = d.to_contract_dict()
        self.assertNotIn("guarantee_profiles", encoded)
        self.assertNotIn("supports_async_confirmation", encoded["operation_contracts"]["purchase_order.create"])

    async def test_kit_compares_driver_observations_to_expected_semantics(self):
        kit = ConnectorConformanceKit(REALITY_FAILURE_MATRIX[:3])

        async def driver(vector):
            return ConformanceObservation(vector.vector_id, vector.expected, {"driver": "unit"})

        report = await kit.run(driver)
        self.assertTrue(report.ok)
        self.assertEqual(report.total_executed, 3)
        self.assertEqual(report.skipped, ())

    async def test_kit_reports_mismatch_without_rewriting_expectation(self):
        kit = ConnectorConformanceKit(REALITY_FAILURE_MATRIX[:1])

        async def driver(vector):
            return ConformanceObservation(vector.vector_id, ExpectedBehavior.REJECT)

        report = await kit.run(driver)
        self.assertFalse(report.ok)
        self.assertEqual(report.failed, ("CF-001",))

    async def test_kit_tracks_explicitly_skipped_vectors(self):
        kit = ConnectorConformanceKit(REALITY_FAILURE_MATRIX[:2])

        async def driver(vector):
            if vector.vector_id == "CF-002":
                return None
            return ConformanceObservation(vector.vector_id, vector.expected)

        report = await kit.run(driver)
        self.assertEqual(report.passed, ("CF-001",))
        self.assertEqual(report.skipped, ("CF-002",))


if __name__ == "__main__":
    unittest.main()

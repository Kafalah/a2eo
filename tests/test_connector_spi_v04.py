# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from connectors.capabilities import ConnectorCapabilities
from connectors.contracts import ConnectorOutcome
from connectors.sandbox import ERPSandboxConnector, InMemoryEnterpriseSandboxConnector, TMSSandboxConnector, WMSSandboxConnector
from connectors.sdk import EnterpriseConnectorBase
from connectors.spi import ConnectorContractError, ConnectorDescriptor, legacy_capabilities, require_operation


class IncompleteLookupConnector(EnterpriseConnectorBase):
    descriptor = ConnectorDescriptor(
        "incomplete", "ERP", frozenset({"purchase_order.create"}),
        ConnectorCapabilities(False, True, False, False),
    )

    async def execute(self, *, operation, effect_key, payload):
        raise AssertionError("not used")


class ConnectorSPIV04Tests(unittest.IsolatedAsyncioTestCase):
    async def test_sandbox_stable_key_deduplicates(self):
        c = InMemoryEnterpriseSandboxConnector()
        a = await c.execute(operation="purchase_order.create", effect_key="effect-1", payload={"amount": 100})
        b = await c.execute(operation="purchase_order.create", effect_key="effect-1", payload={"amount": 100})
        self.assertEqual(a.external_ref, b.external_ref)
        self.assertEqual(len(c.by_key), 1)
        with self.assertRaisesRegex(ValueError, "different payload"):
            await c.execute(
                operation="purchase_order.create",
                effect_key="effect-1",
                payload={"amount": 101},
            )

    async def test_unsupported_operation_fails_before_execution(self):
        c = InMemoryEnterpriseSandboxConnector(operations={"purchase_order.create"})
        with self.assertRaises(ConnectorContractError):
            await c.execute(operation="transport.book", effect_key="effect-1", payload={})

    async def test_lookup_capability_misdeclaration_fails_closed(self):
        c = IncompleteLookupConnector()
        with self.assertRaises(ConnectorContractError):
            await c.lookup(operation="purchase_order.create", effect_key="effect-1")

    async def test_dry_run_does_not_create_live_record(self):
        c = InMemoryEnterpriseSandboxConnector()
        result = await c.dry_run(operation="purchase_order.create", effect_key="effect-1", payload={"amount": 1})
        self.assertEqual(result.outcome, ConnectorOutcome.COMPLETED)
        self.assertEqual(c.by_key, {})
        self.assertEqual(len(c.dry_runs), 1)

    async def test_require_operation_checks_descriptor(self):
        c = InMemoryEnterpriseSandboxConnector(operations={"purchase_order.create"})
        d = require_operation(c, "purchase_order.create")
        self.assertEqual(d.system_type, "ERP")
        with self.assertRaises(ConnectorContractError):
            require_operation(c, "inventory.reserve")


    async def test_named_enterprise_sandboxes_declare_correct_system_scopes(self):
        erp = ERPSandboxConnector()
        wms = WMSSandboxConnector()
        tms = TMSSandboxConnector()
        self.assertEqual(erp.descriptor.system_type, "ERP")
        self.assertEqual(wms.descriptor.system_type, "WMS")
        self.assertEqual(tms.descriptor.system_type, "TMS")
        self.assertTrue(erp.descriptor.supports("purchase_order.create"))
        self.assertTrue(wms.descriptor.supports("goods_receipt.record"))
        self.assertTrue(tms.descriptor.supports("transport.book"))

    async def test_connector_schema_requires_explicit_dry_run_capability(self):
        schema = json.loads(Path("schemas/connector-contract.schema.json").read_text())
        validator = Draft202012Validator(schema)
        candidate = {
            "contract_version": "0.4.2",
            "connector_id": "erp-1",
            "system_type": "ERP",
            "operations": ["purchase_order.create"],
            "operation_contracts": {
                "purchase_order.create": {
                    "supports_stable_idempotency_key": True,
                    "supports_lookup_by_effect_key": True,
                    "supports_compensation": True,
                    "not_found_proves_no_effect": False,
                    "compensation_supports_stable_idempotency_key": False,
                    "compensation_supports_lookup_by_effect_key": False,
                    "compensation_not_found_proves_no_effect": False
                }
            }
        }
        self.assertTrue(list(validator.iter_errors(candidate)))
        candidate["operation_contracts"]["purchase_order.create"]["supports_dry_run"] = False
        self.assertEqual(list(validator.iter_errors(candidate)), [])

    async def test_legacy_connector_without_capabilities_is_rejected(self):
        class OldConnector:
            pass
        with self.assertRaises(ConnectorContractError):
            legacy_capabilities(OldConnector())


if __name__ == "__main__":
    unittest.main()

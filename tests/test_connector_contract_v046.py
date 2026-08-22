# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from connectors.capabilities import ConnectorCapabilities
from connectors.sdk import descriptor_from_contract
from connectors.spi import ConnectorContractError, ConnectorDescriptor


class ConnectorContractV046Tests(unittest.TestCase):
    def test_v046_schema_accepts_derived_profile_contract(self):
        cap = ConnectorCapabilities(True, True, False, False)
        contract = ConnectorDescriptor(
            "v2", "ERP", frozenset({"purchase_order.create"}),
            operation_contracts={"purchase_order.create": cap},
        ).to_contract_dict()
        schema = json.loads(Path("schemas/connector-contract.schema.json").read_text())
        self.assertEqual(list(Draft202012Validator(schema).iter_errors(contract)), [])

    def test_v042_contract_remains_accepted(self):
        cap = ConnectorCapabilities(False, True, False, False)
        d = ConnectorDescriptor(
            "legacy", "ERP", frozenset({"purchase_order.create"}),
            operation_contracts={"purchase_order.create": cap}, contract_version="0.4.2",
        )
        encoded = d.to_contract_dict()
        parsed = descriptor_from_contract(encoded)
        self.assertEqual(parsed.contract_version, "0.4.2")
        self.assertFalse(parsed.safety_for("purchase_order.create").supports_async_confirmation)

    def test_profile_tampering_is_rejected_even_when_shape_is_valid(self):
        cap = ConnectorCapabilities(True, True, False, False)
        encoded = ConnectorDescriptor(
            "v2", "ERP", frozenset({"purchase_order.create"}),
            operation_contracts={"purchase_order.create": cap},
        ).to_contract_dict()
        encoded["guarantee_profiles"]["purchase_order.create"]["conformance_level"] = "L0_MANUAL"
        with self.assertRaisesRegex(ConnectorContractError, "guarantee_profiles"):
            descriptor_from_contract(encoded)

    def test_new_flags_must_be_boolean(self):
        cap = ConnectorCapabilities(True, True, False, False)
        encoded = ConnectorDescriptor(
            "v2", "ERP", frozenset({"purchase_order.create"}),
            operation_contracts={"purchase_order.create": cap},
        ).to_contract_dict()
        encoded["operation_contracts"]["purchase_order.create"]["supports_cancellation"] = "yes"
        with self.assertRaises(ConnectorContractError):
            descriptor_from_contract(encoded)


if __name__ == "__main__":
    unittest.main()

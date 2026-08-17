# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import unittest

from bindings.aip.wire_v0201 import (
    AIPWireValidationError,
    build_rpc_request,
    validate_product,
    validate_rpc_request,
    validate_rpc_response,
)


AIC = "1.2.156.3088.1.1.34C2.478BDF.3GF546.0JU4"


def command(**overrides):
    out = {
        "type": "task-command",
        "id": "msg-001",
        "sentAt": "2026-08-15T12:00:00Z",
        "senderRole": "leader",
        "senderId": AIC,
        "command": "start",
        "dataItems": [{"type": "data", "data": {"task": "procure"}}],
    }
    out.update(overrides)
    return out


class AIPWireV0201Tests(unittest.TestCase):
    def test_valid_direct_rpc_request_uses_exact_wire_names(self):
        req = build_rpc_request(request_id="req-1", command=command(sessionId="session-1"))
        self.assertEqual(req["jsonrpc"], "2.0")
        self.assertEqual(req["method"], "rpc")
        self.assertEqual(req["params"]["command"]["senderId"], AIC)
        self.assertEqual(req["params"]["command"]["sessionId"], "session-1")
        validate_rpc_request(req)

    def test_rpc_method_must_be_rpc(self):
        req = {"jsonrpc": "2.0", "method": "tasks/start", "id": 1, "params": {"command": command()}}
        with self.assertRaises(AIPWireValidationError):
            validate_rpc_request(req)

    def test_task_command_type_is_exact(self):
        req = {"jsonrpc": "2.0", "method": "rpc", "id": 1, "params": {"command": command(type="task")}}
        with self.assertRaises(AIPWireValidationError):
            validate_rpc_request(req)

    def test_sender_role_is_closed_enum(self):
        req = {"jsonrpc": "2.0", "method": "rpc", "id": 1, "params": {"command": command(senderRole="client")}}
        with self.assertRaises(AIPWireValidationError):
            validate_rpc_request(req)

    def test_file_uri_and_bytes_are_mutually_exclusive(self):
        req = {
            "jsonrpc": "2.0", "method": "rpc", "id": 1,
            "params": {"command": command(dataItems=[{"type": "file", "uri": "https://x", "bytes": "AA=="}])},
        }
        with self.assertRaises(AIPWireValidationError):
            validate_rpc_request(req)

    def test_product_requires_data_items(self):
        with self.assertRaises(AIPWireValidationError):
            validate_product({"id": "product-1"})

    def test_response_task_state_must_match_official_enum(self):
        response = {
            "jsonrpc": "2.0", "id": "req-1",
            "result": {
                "type": "task-result", "id": "result-1", "sentAt": "2026-08-15T12:01:00Z",
                "senderRole": "partner", "senderId": AIC, "taskId": "task-1",
                "status": {"state": "done", "stateChangedAt": "2026-08-15T12:01:00Z"},
            },
        }
        with self.assertRaises(AIPWireValidationError):
            validate_rpc_response(response)

    def test_response_requires_exactly_one_result_or_error(self):
        with self.assertRaises(AIPWireValidationError):
            validate_rpc_response({"jsonrpc": "2.0", "id": 1})


if __name__ == "__main__":
    unittest.main()

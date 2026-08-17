# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest

from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from bindings.mcp.adapter import (
    CANCEL_TOOL, CREATE_TOOL, GET_TOOL, MCP_VERSION, create_router,
)
from hosted.models import TaskState
from hosted.store import Store


class MCPBindingTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="a2eo-mcp-")
        self.store = Store(self.td.name + "/mcp.db")

        def auth(x_api_key: str | None = Header(default=None, alias="X-API-Key"),
                 x_tenant_id: str | None = Header(default=None, alias="X-Tenant-Id")) -> str:
            if x_api_key != "tenant-a-secret" or x_tenant_id != "tenant-a":
                raise HTTPException(status_code=401)
            return "tenant-a"

        app = FastAPI(); app.include_router(create_router(self.store, auth))
        self.client = TestClient(app)
        self.auth_headers = {"X-API-Key": "tenant-a-secret", "X-Tenant-Id": "tenant-a"}

    def tearDown(self):
        self.td.cleanup()

    def body(self, method: str, params: dict | None = None, request_id: str = "r-1") -> dict:
        params = dict(params or {})
        params["_meta"] = {
            "io.modelcontextprotocol/protocolVersion": MCP_VERSION,
            "io.modelcontextprotocol/clientInfo": {"name": "test-client", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {},
        }
        return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}

    def headers(self, method: str, name: str | None = None, version: str = MCP_VERSION) -> dict:
        out = dict(self.auth_headers)
        out.update({"MCP-Protocol-Version": version, "Mcp-Method": method})
        if name is not None:
            out["Mcp-Name"] = name
        return out

    def call(self, method: str, params: dict | None = None, name: str | None = None, request_id: str = "r-1"):
        return self.client.post("/mcp", headers=self.headers(method, name), json=self.body(method, params, request_id))

    def test_server_discover(self):
        r = self.call("server/discover")
        self.assertEqual(r.status_code, 200)
        result = r.json()["result"]
        self.assertEqual(result["supportedVersions"], [MCP_VERSION])
        self.assertIn("tools", result["capabilities"])
        self.assertEqual(result["cacheScope"], "private")

    def test_tools_list_is_deterministic_and_has_schemas(self):
        r = self.call("tools/list")
        self.assertEqual(r.status_code, 200)
        tools = r.json()["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], [CREATE_TOOL, GET_TOOL, CANCEL_TOOL])
        self.assertTrue(all(isinstance(t["inputSchema"], dict) for t in tools))
        self.assertEqual(r.json()["result"]["resultType"], "complete")

    def test_create_and_get_task(self):
        args = {"part_number": "6205-2RS", "quantity": 2, "deadline_hours": 8,
                "max_total_cost": 2000, "destination_id": "plant-a", "idempotency_key": "mcp-create-001"}
        create = self.call("tools/call", {"name": CREATE_TOOL, "arguments": args}, CREATE_TOOL, "create-1")
        self.assertEqual(create.status_code, 200)
        result = create.json()["result"]
        self.assertFalse(result["isError"])
        task = result["structuredContent"]
        self.assertEqual(task["state"], TaskState.SUBMITTED.value)
        self.assertNotIn("lease_token", task)
        self.assertNotIn("worker_id", task)
        self.store.claim_next("worker-secret", lease_seconds=30, max_attempts=3)
        get = self.call("tools/call", {"name": GET_TOOL, "arguments": {"task_id": task["task_id"]}}, GET_TOOL, "get-1")
        exposed = get.json()["result"]["structuredContent"]
        self.assertEqual(exposed["task_id"], task["task_id"])
        self.assertNotIn("lease_token", exposed); self.assertNotIn("worker_id", exposed); self.assertNotIn("lease_expires_at", exposed)

    def test_idempotent_create_reuses_task(self):
        args = {"part_number": "6205-2RS", "quantity": 2, "deadline_hours": 8,
                "max_total_cost": 2000, "destination_id": "plant-a", "idempotency_key": "mcp-idem-001"}
        a = self.call("tools/call", {"name": CREATE_TOOL, "arguments": args}, CREATE_TOOL, "a").json()["result"]["structuredContent"]
        b = self.call("tools/call", {"name": CREATE_TOOL, "arguments": args}, CREATE_TOOL, "b").json()["result"]["structuredContent"]
        self.assertEqual(a["task_id"], b["task_id"])
        self.assertTrue(b["idempotent_replay"])

    def test_cancel_submitted_task(self):
        args = {"part_number": "6205-2RS", "quantity": 2, "deadline_hours": 8,
                "max_total_cost": 2000, "destination_id": "plant-a"}
        task = self.call("tools/call", {"name": CREATE_TOOL, "arguments": args}, CREATE_TOOL, "create-cancel").json()["result"]["structuredContent"]
        r = self.call("tools/call", {"name": CANCEL_TOOL, "arguments": {"task_id": task["task_id"], "note": "test"}}, CANCEL_TOOL, "cancel-1")
        self.assertEqual(r.json()["result"]["structuredContent"]["state"], TaskState.CANCELED.value)

    def test_header_method_mismatch_fails_with_32020(self):
        body = self.body("tools/list")
        r = self.client.post("/mcp", headers=self.headers("server/discover"), json=body)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], -32020)

    def test_tool_name_header_mismatch_fails_with_32020(self):
        body = self.body("tools/call", {"name": GET_TOOL, "arguments": {"task_id": "x"}})
        r = self.client.post("/mcp", headers=self.headers("tools/call", CREATE_TOOL), json=body)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], -32020)

    def test_unsupported_protocol_version_is_explicit(self):
        body = self.body("server/discover")
        body["params"]["_meta"]["io.modelcontextprotocol/protocolVersion"] = "1900-01-01"
        r = self.client.post("/mcp", headers=self.headers("server/discover", version="1900-01-01"), json=body)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], -32022)
        self.assertIn(MCP_VERSION, r.json()["error"]["data"]["supported"])


    def test_missing_client_capabilities_is_rejected(self):
        body = self.body("server/discover")
        del body["params"]["_meta"]["io.modelcontextprotocol/clientCapabilities"]
        r = self.client.post("/mcp", headers=self.headers("server/discover"), json=body)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["error"]["code"], -32602)

    def test_other_tenant_cannot_read_handle(self):
        args = {"part_number": "6205-2RS", "quantity": 2, "deadline_hours": 8,
                "max_total_cost": 2000, "destination_id": "plant-a"}
        task = self.call("tools/call", {"name": CREATE_TOOL, "arguments": args}, CREATE_TOOL, "create-tenant").json()["result"]["structuredContent"]
        # A different auth dependency is not installed in this isolated test server, so
        # verify the Store tenant boundary directly: opaque handles are names, not capabilities.
        with self.assertRaises(KeyError):
            self.store.get_task(task["task_id"], "tenant-b")


if __name__ == "__main__":
    unittest.main(verbosity=2)

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from typing import Any, Callable

from fastapi import APIRouter, Body, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from hosted.models import ProcurementTaskRequest, TaskState
from hosted.store import IdempotencyConflict, StateConflict, Store
from hosted.views import public_task

MCP_VERSION = "2026-07-28"
SERVER_NAME = "a2eo-mcp-binding"
SERVER_VERSION = "0.4.5a0"

CREATE_TOOL = "a2eo_create_procurement_task"
GET_TOOL = "a2eo_get_task"
CANCEL_TOOL = "a2eo_cancel_task"


def _result(request_id: Any, result: dict[str, Any], *, status_code: int = 200) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"jsonrpc": "2.0", "id": request_id, "result": result})


def _error(request_id: Any, code: int, message: str, *, data: Any = None, status_code: int = 400) -> JSONResponse:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return JSONResponse(status_code=status_code, content={"jsonrpc": "2.0", "id": request_id, "error": err})


def _meta(body: dict[str, Any]) -> dict[str, Any]:
    params = body.get("params")
    if not isinstance(params, dict):
        return {}
    meta = params.get("_meta")
    return meta if isinstance(meta, dict) else {}


def _validate_transport_headers(request: Request, body: dict[str, Any]) -> JSONResponse | None:
    request_id = body.get("id")
    method = body.get("method")
    version_header = request.headers.get("MCP-Protocol-Version")
    method_header = request.headers.get("Mcp-Method")
    name_header = request.headers.get("Mcp-Name")
    meta_version = _meta(body).get("io.modelcontextprotocol/protocolVersion")

    if version_header != MCP_VERSION:
        if version_header and version_header != MCP_VERSION:
            return _error(request_id, -32022, "Unsupported protocol version",
                          data={"supported": [MCP_VERSION], "requested": version_header}, status_code=400)
        return _error(request_id, -32020, "Header mismatch: MCP-Protocol-Version header is required", status_code=400)
    if meta_version != MCP_VERSION:
        return _error(request_id, -32020,
                      f"Header mismatch: MCP-Protocol-Version '{version_header}' does not match body _meta protocol version '{meta_version}'",
                      status_code=400)
    client_caps = _meta(body).get("io.modelcontextprotocol/clientCapabilities")
    if not isinstance(client_caps, dict):
        return _error(request_id, -32602, "Missing required _meta.io.modelcontextprotocol/clientCapabilities", status_code=400)
    if not isinstance(method, str) or method_header != method:
        return _error(request_id, -32020,
                      f"Header mismatch: Mcp-Method '{method_header}' does not match body method '{method}'", status_code=400)
    if method == "tools/call":
        params = body.get("params") if isinstance(body.get("params"), dict) else {}
        name = params.get("name")
        if not isinstance(name, str) or name_header != name:
            return _error(request_id, -32020,
                          f"Header mismatch: Mcp-Name '{name_header}' does not match body name '{name}'", status_code=400)
    return None


def _task_output_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": True,
        "required": ["task_id", "tenant_id", "trace_id", "state", "request", "created_at", "updated_at"],
        "properties": {
            "task_id": {"type": "string"},
            "tenant_id": {"type": "string"},
            "trace_id": {"type": "string"},
            "state": {"type": "string"},
            "request": {"type": "object"},
            "result": {"type": ["object", "null"]},
            "error": {"type": ["object", "null"]},
            "created_at": {"type": "string"},
            "updated_at": {"type": "string"},
            "attempt_count": {"type": "integer", "minimum": 0},
        },
    }


def _tools() -> list[dict[str, Any]]:
    create_schema = ProcurementTaskRequest.model_json_schema()
    create_schema["properties"]["idempotency_key"] = {
        "type": ["string", "null"], "minLength": 8, "maxLength": 200,
        "description": "Optional A2EO business idempotency key / 可选业务幂等键",
    }
    return [
        {
            "name": CREATE_TOOL,
            "title": "Create procurement task / 创建采购任务",
            "description": "Create an asynchronous industrial spare-parts procurement/logistics task. This creates a task handle; it does not directly create a real purchase order.",
            "inputSchema": create_schema,
            "outputSchema": _task_output_schema(),
        },
        {
            "name": GET_TOOL,
            "title": "Get procurement task / 查询采购任务",
            "description": "Read a task by opaque task_id. Authorization is checked on every call.",
            "inputSchema": {"type": "object", "additionalProperties": False, "properties": {"task_id": {"type": "string", "minLength": 1}}, "required": ["task_id"]},
            "outputSchema": _task_output_schema(),
        },
        {
            "name": CANCEL_TOOL,
            "title": "Cancel procurement task / 取消采购任务",
            "description": "Cancel only when the A2EO task is still safely cancelable (submitted or waiting for human input).",
            "inputSchema": {"type": "object", "additionalProperties": False, "properties": {"task_id": {"type": "string", "minLength": 1}, "note": {"type": ["string", "null"], "maxLength": 2000}}, "required": ["task_id"]},
            "outputSchema": _task_output_schema(),
        },
    ]


def _tool_result(value: dict[str, Any], *, is_error: bool = False) -> dict[str, Any]:
    return {
        "resultType": "complete",
        "content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False, sort_keys=True)}],
        "structuredContent": value,
        "isError": is_error,
        "_meta": {"io.modelcontextprotocol/serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}},
    }


def _tool_execution_error(code: str, message: str, **extra: Any) -> dict[str, Any]:
    payload = {"error": {"code": code, "message": message, **extra}}
    return _tool_result(payload, is_error=True)


def create_router(store: Store, require_auth: Callable[..., str]) -> APIRouter:
    router = APIRouter()

    @router.post("/mcp", tags=["mcp"])
    def mcp_endpoint(request: Request, body: dict[str, Any] = Body(...), tenant: str = Depends(require_auth)):
        request_id = body.get("id")
        if body.get("jsonrpc") != "2.0" or request_id is None or not isinstance(body.get("method"), str):
            return _error(request_id, -32600, "Invalid Request", status_code=400)
        mismatch = _validate_transport_headers(request, body)
        if mismatch is not None:
            return mismatch
        method = body["method"]

        if method == "server/discover":
            return _result(request_id, {
                "resultType": "complete",
                "supportedVersions": [MCP_VERSION],
                "capabilities": {"tools": {"listChanged": False}},
                "_meta": {"io.modelcontextprotocol/serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}},
                "instructions": "A2EO experimental MCP binding. A2EO complements rather than replaces MCP/A2A/AIP. Create/read/cancel industrial procurement coordination tasks. Real purchasing/payment side effects are not exposed by this alpha binding.",
                "ttlMs": 300000,
                "cacheScope": "private",
            })

        if method == "tools/list":
            return _result(request_id, {
                "resultType": "complete",
                "tools": _tools(),
                "ttlMs": 300000,
                "cacheScope": "private",
                "_meta": {"io.modelcontextprotocol/serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}},
            })

        if method != "tools/call":
            return _error(request_id, -32601, f"Method not found: {method}", status_code=404)

        params = body.get("params") if isinstance(body.get("params"), dict) else {}
        name = params.get("name")
        arguments = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        if name not in {CREATE_TOOL, GET_TOOL, CANCEL_TOOL}:
            return _error(request_id, -32602, f"Unknown tool: {name}", status_code=400)

        try:
            if name == CREATE_TOOL:
                args = dict(arguments)
                idem = args.pop("idempotency_key", None)
                if idem is not None and not (8 <= len(str(idem)) <= 200):
                    return _result(request_id, _tool_execution_error("INVALID_IDEMPOTENCY_KEY", "idempotency_key must contain 8-200 characters"))
                validated = ProcurementTaskRequest.model_validate(args).model_dump()
                task, replay = store.create_task(tenant, validated, str(idem) if idem is not None else None)
                view = public_task(task); view["idempotent_replay"] = replay
                return _result(request_id, _tool_result(view))

            task_id = arguments.get("task_id")
            if not isinstance(task_id, str) or not task_id:
                return _result(request_id, _tool_execution_error("INVALID_TASK_ID", "task_id is required"))
            if name == GET_TOOL:
                return _result(request_id, _tool_result(public_task(store.get_task(task_id, tenant))))

            task = store.get_task(task_id, tenant)
            if not store.verify_event_chain(task_id, tenant):
                return _result(request_id, _tool_execution_error("AUDIT_CHAIN_INVALID", "Task audit chain integrity check failed"))
            if task["state"] not in {TaskState.SUBMITTED.value, TaskState.INPUT_REQUIRED.value}:
                return _result(request_id, _tool_execution_error("TASK_NOT_CANCELABLE", "Task is not in a safely cancelable state", state=task["state"]))
            expected = {TaskState.SUBMITTED} if task["state"] == TaskState.SUBMITTED.value else {TaskState.INPUT_REQUIRED}
            result = dict(task.get("result") or {})
            result["outcome"] = "CANCELED"
            result["cancel"] = {"via": "MCP", "note": arguments.get("note")}
            store.set_state(task_id, TaskState.CANCELED, result=result, event_type="mcp.task.canceled",
                            detail=result["cancel"], expected_states=expected)
            return _result(request_id, _tool_result(public_task(store.get_task(task_id, tenant))))
        except ValidationError as exc:
            return _result(request_id, _tool_execution_error("INVALID_TOOL_ARGUMENTS", str(exc)))
        except KeyError:
            return _result(request_id, _tool_execution_error("TASK_NOT_FOUND", "Task was not found or is not visible to this tenant"))
        except IdempotencyConflict as exc:
            return _result(request_id, _tool_execution_error("IDEMPOTENCY_CONFLICT", str(exc)))
        except StateConflict as exc:
            return _result(request_id, _tool_execution_error("STATE_CONFLICT", str(exc), current=exc.current, target=exc.target))

    return router

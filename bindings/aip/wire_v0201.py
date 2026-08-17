# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any


TASK_COMMAND_TYPES = {"get", "start", "continue", "cancel", "complete", "re-stream"}
TASK_STATES = {
    "accepted",
    "working",
    "awaiting-input",
    "awaiting-completion",
    "completed",
    "canceled",
    "failed",
    "rejected",
}
SENDER_ROLES = {"leader", "partner"}
DATA_ITEM_TYPES = {"text", "file", "data"}


class AIPWireValidationError(ValueError):
    def __init__(self, path: str, message: str):
        super().__init__(f"{path}: {message}")
        self.path = path
        self.message = message


def _require_dict(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise AIPWireValidationError(path, "must be an object")
    return value


def _require_str(obj: dict[str, Any], key: str, path: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value:
        raise AIPWireValidationError(f"{path}.{key}", "must be a non-empty string")
    return value


def _validate_iso8601(value: str, path: str) -> None:
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AIPWireValidationError(path, "must be an ISO 8601 date-time string") from exc
    if dt.tzinfo is None:
        raise AIPWireValidationError(path, "must include a timezone offset")


def validate_data_item(item: Any, path: str = "dataItem") -> dict[str, Any]:
    obj = _require_dict(item, path)
    item_type = _require_str(obj, "type", path)
    if item_type not in DATA_ITEM_TYPES:
        raise AIPWireValidationError(f"{path}.type", f"unsupported data item type {item_type!r}")
    metadata = obj.get("metadata")
    if metadata is not None and not isinstance(metadata, dict):
        raise AIPWireValidationError(f"{path}.metadata", "must be an object when present")

    if item_type == "text":
        if not isinstance(obj.get("text"), str):
            raise AIPWireValidationError(f"{path}.text", "must be a string")
    elif item_type == "file":
        for key in ("name", "mimeType", "uri", "bytes"):
            if key in obj and obj[key] is not None and not isinstance(obj[key], str):
                raise AIPWireValidationError(f"{path}.{key}", "must be a string when present")
        if obj.get("uri") is not None and obj.get("bytes") is not None:
            raise AIPWireValidationError(path, "uri and bytes are mutually exclusive")
    elif item_type == "data":
        if not isinstance(obj.get("data"), dict):
            raise AIPWireValidationError(f"{path}.data", "must be an object")
    return obj


def validate_message_base(message: Any, path: str = "message") -> dict[str, Any]:
    obj = _require_dict(message, path)
    _require_str(obj, "type", path)
    _require_str(obj, "id", path)
    sent_at = _require_str(obj, "sentAt", path)
    _validate_iso8601(sent_at, f"{path}.sentAt")
    sender_role = _require_str(obj, "senderRole", path)
    if sender_role not in SENDER_ROLES:
        raise AIPWireValidationError(f"{path}.senderRole", "must be 'leader' or 'partner'")
    _require_str(obj, "senderId", path)

    if "mentions" in obj and obj["mentions"] is not None:
        mentions = obj["mentions"]
        if mentions != "all" and not (
            isinstance(mentions, list) and all(isinstance(x, str) and x for x in mentions)
        ):
            raise AIPWireValidationError(f"{path}.mentions", "must be 'all' or an array of AIC strings")
    if "dataItems" in obj and obj["dataItems"] is not None:
        if not isinstance(obj["dataItems"], list):
            raise AIPWireValidationError(f"{path}.dataItems", "must be an array")
        for idx, item in enumerate(obj["dataItems"]):
            validate_data_item(item, f"{path}.dataItems[{idx}]")
    for key in ("groupId", "sessionId"):
        if key in obj and obj[key] is not None and not isinstance(obj[key], str):
            raise AIPWireValidationError(f"{path}.{key}", "must be a string when present")
    return obj


def validate_task_command(command: Any, path: str = "command") -> dict[str, Any]:
    obj = validate_message_base(command, path)
    if obj.get("type") != "task-command":
        raise AIPWireValidationError(f"{path}.type", "must equal 'task-command'")
    command_type = _require_str(obj, "command", path)
    if command_type not in TASK_COMMAND_TYPES:
        raise AIPWireValidationError(f"{path}.command", f"unsupported TaskCommandType {command_type!r}")
    if "commandParams" in obj and obj["commandParams"] is not None and not isinstance(obj["commandParams"], dict):
        raise AIPWireValidationError(f"{path}.commandParams", "must be an object when present")
    if "taskId" in obj and obj["taskId"] is not None and not isinstance(obj["taskId"], str):
        raise AIPWireValidationError(f"{path}.taskId", "must be a string when present")
    return obj


def validate_task_status(status: Any, path: str = "status") -> dict[str, Any]:
    obj = _require_dict(status, path)
    state = _require_str(obj, "state", path)
    if state not in TASK_STATES:
        raise AIPWireValidationError(f"{path}.state", f"unsupported TaskState {state!r}")
    changed_at = _require_str(obj, "stateChangedAt", path)
    _validate_iso8601(changed_at, f"{path}.stateChangedAt")
    if "dataItems" in obj and obj["dataItems"] is not None:
        if not isinstance(obj["dataItems"], list):
            raise AIPWireValidationError(f"{path}.dataItems", "must be an array")
        for idx, item in enumerate(obj["dataItems"]):
            validate_data_item(item, f"{path}.dataItems[{idx}]")
    return obj


def validate_product(product: Any, path: str = "product") -> dict[str, Any]:
    obj = _require_dict(product, path)
    _require_str(obj, "id", path)
    for key in ("name", "description"):
        if key in obj and obj[key] is not None and not isinstance(obj[key], str):
            raise AIPWireValidationError(f"{path}.{key}", "must be a string when present")
    if "dataItems" not in obj or not isinstance(obj["dataItems"], list):
        raise AIPWireValidationError(f"{path}.dataItems", "is required and must be an array")
    for idx, item in enumerate(obj["dataItems"]):
        validate_data_item(item, f"{path}.dataItems[{idx}]")
    return obj


def validate_task_result(result: Any, path: str = "result") -> dict[str, Any]:
    obj = validate_message_base(result, path)
    if obj.get("type") != "task-result":
        raise AIPWireValidationError(f"{path}.type", "must equal 'task-result'")
    _require_str(obj, "taskId", path)
    validate_task_status(obj.get("status"), f"{path}.status")
    if "products" in obj and obj["products"] is not None:
        if not isinstance(obj["products"], list):
            raise AIPWireValidationError(f"{path}.products", "must be an array")
        for idx, product in enumerate(obj["products"]):
            validate_product(product, f"{path}.products[{idx}]")
    if "commandHistory" in obj and obj["commandHistory"] is not None:
        if not isinstance(obj["commandHistory"], list):
            raise AIPWireValidationError(f"{path}.commandHistory", "must be an array")
        for idx, command in enumerate(obj["commandHistory"]):
            validate_task_command(command, f"{path}.commandHistory[{idx}]")
    if "statusHistory" in obj and obj["statusHistory"] is not None:
        if not isinstance(obj["statusHistory"], list):
            raise AIPWireValidationError(f"{path}.statusHistory", "must be an array")
        for idx, status in enumerate(obj["statusHistory"]):
            validate_task_status(status, f"{path}.statusHistory[{idx}]")
    return obj


def validate_rpc_request(request: Any) -> dict[str, Any]:
    obj = _require_dict(request, "request")
    if obj.get("jsonrpc") != "2.0":
        raise AIPWireValidationError("request.jsonrpc", "must equal '2.0'")
    if obj.get("method") != "rpc":
        raise AIPWireValidationError("request.method", "must equal 'rpc'")
    if "id" in obj and obj["id"] is not None and not isinstance(obj["id"], (str, int)):
        raise AIPWireValidationError("request.id", "must be string, integer, null, or omitted")
    params = _require_dict(obj.get("params"), "request.params")
    validate_task_command(params.get("command"), "request.params.command")
    return obj


def validate_rpc_response(response: Any) -> dict[str, Any]:
    obj = _require_dict(response, "response")
    if obj.get("jsonrpc") != "2.0":
        raise AIPWireValidationError("response.jsonrpc", "must equal '2.0'")
    if "id" not in obj or (obj["id"] is not None and not isinstance(obj["id"], (str, int))):
        raise AIPWireValidationError("response.id", "must be string, integer, or null")
    has_result = "result" in obj
    has_error = "error" in obj
    if has_result == has_error:
        raise AIPWireValidationError("response", "must contain exactly one of result or error")
    if has_result:
        validate_task_result(obj["result"], "response.result")
    else:
        err = _require_dict(obj["error"], "response.error")
        if not isinstance(err.get("code"), int):
            raise AIPWireValidationError("response.error.code", "must be an integer")
        _require_str(err, "message", "response.error")
    return obj


def build_rpc_request(*, request_id: str | int | None, command: dict[str, Any]) -> dict[str, Any]:
    request = {"jsonrpc": "2.0", "method": "rpc", "id": request_id, "params": {"command": deepcopy(command)}}
    validate_rpc_request(request)
    return request

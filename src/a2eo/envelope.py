# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from typing import Any
from jsonschema import Draft202012Validator, FormatChecker
import json
from pathlib import Path
from .utils import iso, utcnow, uid


class EnvelopeValidator:
    def __init__(self, schema_path: Path) -> None:
        self.schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.validator = Draft202012Validator(self.schema, format_checker=FormatChecker())

    def validate(self, message: dict[str, Any]) -> None:
        self.validator.validate(message)


def make_envelope(*, kind: str, msg_type: str, sender: dict, receiver: dict,
                  payload: dict, trace_id: str, correlation_id: str | None = None,
                  idempotency_key: str | None = None, expires_at: str | None = None,
                  security_context: dict | None = None) -> dict[str, Any]:
    return {
        "spec_version": "0.0.1-draft",
        "message_id": uid("msg"),
        "trace_id": trace_id,
        "correlation_id": correlation_id,
        "idempotency_key": idempotency_key,
        "kind": kind,
        "type": msg_type,
        "sender": sender,
        "receiver": receiver,
        "created_at": iso(utcnow()),
        "expires_at": expires_at,
        "security_context": security_context or {
            "principal_ref": None,
            "delegation_ref": None,
            "policy_ref": "demo-policy-v1",
            "approval_ref": None,
        },
        "payload": payload,
    }

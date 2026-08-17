# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from pathlib import Path
from typing import Any
from .audit import AuditLog
from .envelope import make_envelope
from .validation import SchemaRegistry


class LocalMessageBus:
    """In-process experimental transport.

    It validates the common envelope and records messages, but deliberately does not
    pretend to be AIP/A2A/MCP. Future bindings can replace this transport while the
    domain payloads remain unchanged.
    """

    def __init__(self, schemas: SchemaRegistry, audit: AuditLog) -> None:
        self.schemas = schemas
        self.audit = audit
        self.messages: list[dict[str, Any]] = []

    def send(self, *, kind: str, msg_type: str, sender: dict, receiver: dict,
             payload: dict, trace_id: str, correlation_id: str | None = None,
             idempotency_key: str | None = None) -> dict[str, Any]:
        env = make_envelope(
            kind=kind,
            msg_type=msg_type,
            sender=sender,
            receiver=receiver,
            payload=payload,
            trace_id=trace_id,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
        )
        self.schemas.validate("common-envelope.schema.json", env)
        self.messages.append(env)
        self.audit.append("message.sent", {
            "message_id": env["message_id"],
            "type": env["type"],
            "kind": env["kind"],
            "sender": env["sender"],
            "receiver": env["receiver"],
            "trace_id": env["trace_id"],
            "correlation_id": env["correlation_id"],
        })
        return env

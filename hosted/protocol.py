# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any


class EnvelopeValidationError(RuntimeError):
    pass


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def envelope(*, trace_id: str, correlation_id: str, idem: str, kind: str, msg_type: str,
             sender: str, receiver: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "spec_version": "0.1.0-alpha",
        "message_id": uid("msg"),
        "trace_id": trace_id,
        "correlation_id": correlation_id,
        "idempotency_key": idem,
        "kind": kind,
        "type": msg_type,
        "sender": {"agent_id": sender},
        "receiver": {"agent_id": receiver},
        "created_at": iso_now(),
        "payload": payload,
    }


def _parse_time(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception as exc:
        raise EnvelopeValidationError("INVALID_CREATED_AT") from exc


def validate_response_envelope(
    response: dict[str, Any],
    *,
    request: dict[str, Any],
    expected_sender: str,
    expected_type: str,
    max_age_seconds: float,
) -> None:
    required = ("message_id", "trace_id", "correlation_id", "idempotency_key", "kind", "type", "sender", "receiver", "created_at", "payload")
    for field in required:
        if field not in response:
            raise EnvelopeValidationError(f"MISSING_{field.upper()}")
    if not isinstance(response.get("payload"), dict):
        raise EnvelopeValidationError("INVALID_PAYLOAD")
    sender = (response.get("sender") or {}).get("agent_id")
    receiver = (response.get("receiver") or {}).get("agent_id")
    expected_receiver = (request.get("sender") or {}).get("agent_id")
    if response.get("trace_id") != request.get("trace_id"):
        raise EnvelopeValidationError("TRACE_MISMATCH")
    if response.get("correlation_id") != request.get("correlation_id"):
        raise EnvelopeValidationError("CORRELATION_MISMATCH")
    if response.get("idempotency_key") != request.get("idempotency_key"):
        raise EnvelopeValidationError("IDEMPOTENCY_MISMATCH")
    if sender != expected_sender:
        raise EnvelopeValidationError("SENDER_MISMATCH")
    if receiver != expected_receiver:
        raise EnvelopeValidationError("RECEIVER_MISMATCH")
    if response.get("type") != expected_type:
        raise EnvelopeValidationError("TYPE_MISMATCH")
    if response.get("kind") not in {"response", "decision", "event"}:
        raise EnvelopeValidationError("INVALID_RESPONSE_KIND")
    created = _parse_time(str(response.get("created_at")))
    if created.tzinfo is None:
        raise EnvelopeValidationError("CREATED_AT_MUST_BE_TZ_AWARE")
    age = abs((datetime.now(timezone.utc) - created.astimezone(timezone.utc)).total_seconds())
    if age > max_age_seconds:
        raise EnvelopeValidationError("STALE_OR_FUTURE_RESPONSE")

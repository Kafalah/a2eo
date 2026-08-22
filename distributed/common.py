# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


IMPLEMENTATION_VERSION = "0.4.5a0"
DEMO_ENVELOPE_VERSION = "0.4.5-alpha"


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def make_envelope(*, trace_id: str, correlation_id: str, idem: str, kind: str,
                  msg_type: str, sender: str, receiver: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "spec_version": DEMO_ENVELOPE_VERSION,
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


def post_json(url: str, body: dict[str, Any], timeout: float = 3.0) -> dict[str, Any]:
    raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=raw, method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_json(url: str, timeout: float = 1.0) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


class AuditJournal:
    """Thread-safe JSONL audit journal / 线程安全 JSONL 审计日志。"""

    def __init__(self, path: str | None):
        self.path = Path(path) if path else None
        self._lock = threading.Lock()
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text("", encoding="utf-8")

    def record(self, event: str, *, trace_id: str, detail: dict[str, Any]) -> None:
        if not self.path:
            return
        row = {"at": iso_now(), "event": event, "trace_id": trace_id, "detail": detail}
        with self._lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")


def wait_health(url: str, timeout: float = 6.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if get_json(url, timeout=0.3).get("status") == "ok":
                return
        except Exception:
            time.sleep(0.05)
    raise RuntimeError(f"service did not become healthy: {url}")

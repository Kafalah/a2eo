# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from typing import Any
from .utils import iso, utcnow


@dataclass
class AuditRecord:
    sequence: int
    timestamp: str
    event_type: str
    data: dict[str, Any]
    previous_hash: str
    hash: str


class AuditLog:
    """Small tamper-evident hash chain for the experiment."""

    def __init__(self) -> None:
        self.records: list[AuditRecord] = []

    @staticmethod
    def _digest(sequence: int, timestamp: str, event_type: str, data: dict[str, Any], previous_hash: str) -> str:
        canonical = json.dumps(
            {
                "sequence": sequence,
                "timestamp": timestamp,
                "event_type": event_type,
                "data": data,
                "previous_hash": previous_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        return sha256(canonical.encode("utf-8")).hexdigest()

    def append(self, event_type: str, data: dict[str, Any]) -> AuditRecord:
        seq = len(self.records) + 1
        ts = iso(utcnow())
        prev = self.records[-1].hash if self.records else "GENESIS"
        digest = self._digest(seq, ts, event_type, data, prev)
        rec = AuditRecord(seq, ts, event_type, data, prev, digest)
        self.records.append(rec)
        return rec

    def verify(self) -> bool:
        previous = "GENESIS"
        for rec in self.records:
            expected = self._digest(rec.sequence, rec.timestamp, rec.event_type, rec.data, previous)
            if expected != rec.hash or rec.previous_hash != previous:
                return False
            previous = rec.hash
        return True

    def export(self) -> list[dict[str, Any]]:
        return [asdict(r) for r in self.records]

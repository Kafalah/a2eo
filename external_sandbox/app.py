# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI(title="A2EO External ERP Sandbox", version="0.4.5-alpha")
_LOCK = threading.Lock()


def _db_path() -> str:
    return os.environ.get("A2EO_EXTERNAL_SANDBOX_DB", "/tmp/a2eo-external-sandbox.sqlite")


def _conn() -> sqlite3.Connection:
    p = Path(_db_path())
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p)
    c.row_factory = sqlite3.Row
    c.executescript(
        """CREATE TABLE IF NOT EXISTS effects(
             operation TEXT NOT NULL,
             effect_key TEXT NOT NULL,
             external_ref TEXT NOT NULL,
             payload_json TEXT NOT NULL,
             compensated INTEGER NOT NULL DEFAULT 0,
             PRIMARY KEY(operation,effect_key),
             UNIQUE(external_ref)
           );
           CREATE TABLE IF NOT EXISTS compensations(
             operation TEXT NOT NULL,
             effect_key TEXT NOT NULL,
             compensation_ref TEXT NOT NULL,
             source_external_ref TEXT NOT NULL,
             request_hash TEXT NOT NULL,
             request_json TEXT NOT NULL,
             PRIMARY KEY(operation,effect_key),
             UNIQUE(compensation_ref)
           );"""
    )
    return c


def _require(body: dict[str, Any], name: str) -> Any:
    value = body.get(name)
    if value is None or (isinstance(value, str) and not value.strip()):
        raise HTTPException(status_code=400, detail=f"{name} is required")
    return value


def _test_fault_enabled() -> bool:
    return os.environ.get("A2EO_SANDBOX_TEST_FAULTS") == "1"


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


@app.get("/healthz")
def healthz() -> dict[str, bool]:
    return {"ok": True}


@app.post("/v1/execute")
async def execute(body: dict[str, Any], x_a2eo_test_fault: str | None = Header(default=None)):
    operation = str(_require(body, "operation"))
    effect_key = str(_require(body, "effect_key"))
    payload = body.get("payload")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="payload must be an object")

    fault = x_a2eo_test_fault if _test_fault_enabled() else None
    if fault == "reject_without_effect":
        return {
            "outcome": "REJECTED",
            "external_ref": None,
            "data": {"code": "SANDBOX_BUSINESS_REJECTED", "reason": "test rejection; no effect created"},
        }
    if fault == "error_before_commit":
        return JSONResponse(status_code=503, content={"detail": "test error before commit"})

    with _LOCK, _conn() as c:
        row = c.execute(
            "SELECT * FROM effects WHERE operation=? AND effect_key=?", (operation, effect_key)
        ).fetchone()
        if row is None:
            external_ref = f"EXT-{uuid.uuid4().hex[:12]}"
            c.execute(
                "INSERT INTO effects(operation,effect_key,external_ref,payload_json) VALUES(?,?,?,?)",
                (operation, effect_key, external_ref, _canonical(payload)),
            )
            c.commit()
            row = c.execute(
                "SELECT * FROM effects WHERE operation=? AND effect_key=?", (operation, effect_key)
            ).fetchone()
        elif json.loads(row["payload_json"]) != payload:
            return JSONResponse(
                status_code=409,
                content={"detail": "same effect_key reused with different payload"},
            )
        external_ref = row["external_ref"]
        stored_payload = json.loads(row["payload_json"])

    if fault == "commit_then_503":
        return JSONResponse(status_code=503, content={"detail": "test response lost after commit"})
    if fault == "delay_after_commit":
        await asyncio.sleep(1.0)

    return {"outcome": "COMPLETED", "external_ref": external_ref, "data": stored_payload}


@app.post("/v1/lookup")
def lookup(body: dict[str, Any]):
    operation = str(_require(body, "operation"))
    effect_key = str(_require(body, "effect_key"))
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM effects WHERE operation=? AND effect_key=?", (operation, effect_key)
        ).fetchone()
    if row is None:
        return {"status": "NOT_FOUND", "external_ref": None, "data": {}}
    return {
        "status": "FOUND",
        "external_ref": row["external_ref"],
        "data": json.loads(row["payload_json"]),
    }


@app.post("/v1/compensate")
async def compensate(body: dict[str, Any], x_a2eo_test_fault: str | None = Header(default=None)):
    operation = str(_require(body, "operation"))
    effect_key = str(_require(body, "effect_key"))
    external_ref = str(_require(body, "external_ref"))
    reason = str(_require(body, "reason"))
    payload = body.get("payload") or {}
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="payload must be an object")
    request = {"source_external_ref": external_ref, "reason": reason, "payload": payload}
    request_hash = _hash(request)
    fault = x_a2eo_test_fault if _test_fault_enabled() else None

    if fault == "compensation_reject_without_effect":
        return {
            "outcome": "REJECTED",
            "external_ref": None,
            "data": {"code": "COMPENSATION_REJECTED", "reason": "test rejection; no compensation created"},
        }
    if fault == "compensation_error_before_commit":
        return JSONResponse(status_code=503, content={"detail": "test compensation error before commit"})

    with _LOCK, _conn() as c:
        source = c.execute(
            "SELECT * FROM effects WHERE operation=? AND external_ref=?", (operation, external_ref)
        ).fetchone()
        if source is None:
            return {
                "outcome": "REJECTED",
                "external_ref": None,
                "data": {"code": "SOURCE_NOT_FOUND", "reason": "source external record not found"},
            }
        row = c.execute(
            "SELECT * FROM compensations WHERE operation=? AND effect_key=?", (operation, effect_key)
        ).fetchone()
        source_compensation = c.execute(
            "SELECT * FROM compensations WHERE operation=? AND source_external_ref=?",
            (operation, external_ref),
        ).fetchone()
        if row is None and source_compensation is not None:
            return JSONResponse(
                status_code=409,
                content={"detail": "source external effect already has compensation under a different effect_key"},
            )
        if row is None:
            compensation_ref = f"COMP-{uuid.uuid4().hex[:12]}"
            c.execute(
                "INSERT INTO compensations(operation,effect_key,compensation_ref,source_external_ref,request_hash,request_json) "
                "VALUES(?,?,?,?,?,?)",
                (operation, effect_key, compensation_ref, external_ref, request_hash, _canonical(request)),
            )
            c.execute(
                "UPDATE effects SET compensated=1 WHERE operation=? AND external_ref=?",
                (operation, external_ref),
            )
            c.commit()
            row = c.execute(
                "SELECT * FROM compensations WHERE operation=? AND effect_key=?", (operation, effect_key)
            ).fetchone()
        elif row["request_hash"] != request_hash:
            return JSONResponse(
                status_code=409,
                content={"detail": "same compensation effect_key reused with different request"},
            )
        compensation_ref = row["compensation_ref"]
        stored_request = json.loads(row["request_json"])

    if fault == "compensation_commit_then_503":
        return JSONResponse(status_code=503, content={"detail": "test compensation response lost after commit"})
    if fault == "compensation_delay_after_commit":
        await asyncio.sleep(1.0)

    return {
        "outcome": "COMPLETED",
        "external_ref": compensation_ref,
        "data": {
            "compensated": True,
            "source_external_ref": external_ref,
            "reason": stored_request["reason"],
        },
    }


@app.post("/v1/compensation/lookup")
def lookup_compensation(body: dict[str, Any]):
    operation = str(_require(body, "operation"))
    effect_key = str(_require(body, "effect_key"))
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM compensations WHERE operation=? AND effect_key=?", (operation, effect_key)
        ).fetchone()
    if row is None:
        return {"status": "NOT_FOUND", "external_ref": None, "data": {}}
    request = json.loads(row["request_json"])
    return {
        "status": "FOUND",
        "external_ref": row["compensation_ref"],
        "data": {
            "compensated": True,
            "source_external_ref": row["source_external_ref"],
            "reason": request["reason"],
        },
    }


@app.post("/v1/dry-run")
def dry_run(body: dict[str, Any]):
    operation = str(_require(body, "operation"))
    effect_key = str(_require(body, "effect_key"))
    payload = body.get("payload")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="payload must be an object")
    return {
        "outcome": "COMPLETED",
        "external_ref": None,
        "data": {"would_execute": True, "operation": operation, "effect_key": effect_key, "payload": payload},
    }

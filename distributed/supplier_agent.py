#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""A2EO v0.4.3-alpha Supplier Agent / 供应商 Agent.

Receives rfq.request and returns rfq.quote. Transport is deliberately NOT
embedded in the quote; Factory must ask Logistics Agent separately.
供应商只回答“货物侧”能力，运输能力由 Logistics Agent 独立提供。
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from common import IMPLEMENTATION_VERSION, make_envelope, uid


def iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def build_handler(cfg: argparse.Namespace):
    cache: dict[str, dict[str, Any]] = {}

    class Handler(BaseHTTPRequestHandler):
        server_version = f"A2EO-Supplier/{IMPLEMENTATION_VERSION}"

        def sendj(self, status: int, body: dict[str, Any]) -> None:
            raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers(); self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                self.sendj(200, {"status": "ok", "agent": cfg.supplier_id, "version": IMPLEMENTATION_VERSION}); return
            self.sendj(404, {"error": "NOT_FOUND"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/messages":
                self.sendj(404, {"error": "NOT_FOUND"}); return
            try:
                n = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(n).decode("utf-8"))
            except Exception as exc:
                self.sendj(400, {"error": "INVALID_JSON", "detail": str(exc)}); return
            if req.get("type") != "rfq.request":
                self.sendj(400, {"error": "UNSUPPORTED_MESSAGE_TYPE"}); return
            if cfg.fail:
                self.sendj(503, {"error": "SIMULATED_SUPPLIER_FAILURE", "supplier_id": cfg.supplier_id}); return
            if cfg.delay_ms:
                time.sleep(cfg.delay_ms / 1000)
            p = req.get("payload") or {}
            for k in ("part_number", "quantity"):
                if k not in p:
                    self.sendj(400, {"error": "MISSING_FIELD", "field": k}); return
            idem = req.get("idempotency_key") or ""
            if idem and idem in cache:
                q = dict(cache[idem]); q["idempotent_replay"] = True
            else:
                qty = int(p["quantity"])
                offered = min(qty, cfg.stock)
                q = {
                    "quote_id": uid("Q"),
                    "rfq_id": p.get("rfq_id") or req.get("correlation_id"),
                    "supplier_id": cfg.supplier_id,
                    "origin_id": cfg.origin_id,
                    "part_number": p["part_number"],
                    "requested_quantity": qty,
                    "offered_quantity": offered,
                    "available_quantity": cfg.stock,
                    "unit_price": float(cfg.unit_price),
                    "currency": "CNY",
                    "goods_cost": round(offered * float(cfg.unit_price), 2),
                    "prep_hours": float(cfg.prep_hours),
                    "approved_supplier": not cfg.unapproved,
                    "quote_valid_until": iso(datetime.now(timezone.utc) + timedelta(minutes=cfg.quote_valid_minutes)),
                    "idempotent_replay": False,
                }
                if idem: cache[idem] = dict(q)
            env = make_envelope(
                trace_id=req.get("trace_id") or uid("trace"), correlation_id=req.get("correlation_id") or q["rfq_id"],
                idem=idem, kind="response", msg_type="rfq.quote", sender=cfg.supplier_id,
                receiver=(req.get("sender") or {}).get("agent_id", "factory-agent"), payload=q,
            )
            print(f"[{cfg.supplier_id}] RFQ {p.get('part_number')} x{p.get('quantity')} -> {q['unit_price']} CNY, prep={q['prep_hours']}h", flush=True)
            self.sendj(200, env)

        def log_message(self, fmt: str, *args: Any) -> None: return
    return Handler


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Supplier Agent / 供应商 Agent")
    p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=8102)
    p.add_argument("--supplier-id", default="supplier-a"); p.add_argument("--origin-id", default="supplier-a-origin")
    p.add_argument("--unit-price", type=float, default=320); p.add_argument("--stock", type=int, default=10)
    p.add_argument("--prep-hours", type=float, default=1); p.add_argument("--quote-valid-minutes", type=int, default=60)
    p.add_argument("--unapproved", action="store_true"); p.add_argument("--delay-ms", type=int, default=0)
    p.add_argument("--fail", action="store_true")
    return p.parse_args()


def main() -> None:
    cfg = args(); srv = ThreadingHTTPServer((cfg.host, cfg.port), build_handler(cfg))
    print(f"Supplier Agent / 供应商Agent: {cfg.supplier_id} -> http://{cfg.host}:{cfg.port}/messages", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()

if __name__ == "__main__": main()

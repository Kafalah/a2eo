#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""Deterministic Policy Service / 确定性策略服务."""
from __future__ import annotations

import argparse, json, math
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from common import IMPLEMENTATION_VERSION, make_envelope, uid


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def evaluate(p: dict[str, Any]) -> dict[str, Any]:
    q=p["quote"]; t=p["transport"]; c=p["constraints"]
    reasons=[]

    # Trust boundary: supplier approval comes from buyer-controlled registry/policy context.
    trusted = p.get("trusted_supplier")
    approved = bool(trusted.get("approved")) if isinstance(trusted, dict) else bool(q.get("approved_supplier", False))
    if not approved: reasons.append("SUPPLIER_NOT_APPROVED")

    # Cross-object semantic consistency.
    if q.get("part_number") != c.get("part_number"): reasons.append("PART_NUMBER_MISMATCH")
    if t.get("destination_id") != c.get("destination_id"): reasons.append("DESTINATION_MISMATCH")
    if t.get("origin_id") != q.get("origin_id"): reasons.append("ORIGIN_MISMATCH")
    currency = c.get("currency", "CNY")
    if q.get("currency") != currency or t.get("currency") != currency: reasons.append("CURRENCY_MISMATCH")
    if int(q.get("offered_quantity",0)) < int(c["quantity"]): reasons.append("INSUFFICIENT_QUANTITY")

    try:
        if parse_iso(q["quote_valid_until"]) <= datetime.now(timezone.utc): reasons.append("QUOTE_EXPIRED")
    except Exception: reasons.append("INVALID_QUOTE_EXPIRY")

    try:
        prep=float(q.get("prep_hours")); transit=float(t.get("transit_hours")); unit_price=float(q.get("unit_price")); freight=float(t.get("transport_cost"))
        values=(prep,transit,unit_price,freight,float(c["deadline_hours"]),float(c["max_total_cost"]),float(c["auto_approval_limit"]))
        if not all(math.isfinite(x) for x in values) or prep < 0 or transit < 0 or unit_price < 0 or freight < 0:
            raise ValueError("non-finite or negative")
        goods=unit_price*int(c["quantity"])
        reported_goods=q.get("goods_cost")
        if reported_goods is not None and (not math.isfinite(float(reported_goods)) or abs(float(reported_goods)-goods) > 0.01):
            reasons.append("GOODS_COST_MISMATCH")
        eta=prep+transit; total=goods+freight
    except Exception:
        reasons.append("INVALID_NUMERIC_VALUE"); eta=float("inf"); total=float("inf")

    if math.isfinite(eta):
        if c.get("required_delivery_at"):
            try:
                arrival = datetime.now(timezone.utc) + timedelta(hours=eta)
                if arrival > parse_iso(c["required_delivery_at"]): reasons.append("DEADLINE_MISSED")
            except Exception:
                reasons.append("INVALID_REQUIRED_DELIVERY_AT")
        elif eta > float(c["deadline_hours"]):
            reasons.append("DEADLINE_MISSED")
    if math.isfinite(total) and total > float(c["max_total_cost"]): reasons.append("BUDGET_EXCEEDED")
    if reasons:
        decision="REJECT"
    elif total > float(c["auto_approval_limit"]):
        decision="HUMAN_APPROVAL"; reasons=["ABOVE_AUTO_APPROVAL_LIMIT"]
    else:
        decision="ACCEPT"; reasons=["ALL_CONSTRAINTS_SATISFIED"]
    safe_eta = eta if math.isfinite(eta) else None
    safe_total = round(total,2) if math.isfinite(total) else None
    return {"decision":decision,"reason_codes":reasons,"calculated":{"eta_hours":safe_eta,"total_cost":safe_total,"currency":currency}}


def build_handler():
    class Handler(BaseHTTPRequestHandler):
        def sendj(self,status,body):
            raw=json.dumps(body,ensure_ascii=False).encode(); self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(raw))); self.end_headers(); self.wfile.write(raw)
        def do_GET(self):  # noqa: N802
            if self.path=="/health": self.sendj(200,{"status":"ok","service":"policy-service","version":IMPLEMENTATION_VERSION}); return
            self.sendj(404,{"error":"NOT_FOUND"})
        def do_POST(self):  # noqa: N802
            if self.path!="/messages": self.sendj(404,{"error":"NOT_FOUND"}); return
            try:
                n=int(self.headers.get("Content-Length","0")); req=json.loads(self.rfile.read(n).decode())
                if req.get("type")!="procurement.plan.evaluate": raise ValueError("UNSUPPORTED_MESSAGE_TYPE")
                result=evaluate(req["payload"])
            except Exception as exc: self.sendj(400,{"error":"INVALID_REQUEST","detail":str(exc)}); return
            env=make_envelope(trace_id=req.get("trace_id") or uid("trace"),correlation_id=req.get("correlation_id") or uid("corr"),idem=req.get("idempotency_key") or uid("idem"),
                              kind="decision",msg_type="policy.decision",sender="policy-service",receiver=(req.get("sender") or {}).get("agent_id","factory-agent"),payload=result)
            print(f"[policy] decision={result['decision']} eta={result['calculated']['eta_hours']}h total={result['calculated']['total_cost']}",flush=True)
            self.sendj(200,env)
        def log_message(self,fmt,*args): return
    return Handler


def main():
    p=argparse.ArgumentParser(description="Policy Service / 策略服务"); p.add_argument("--host",default="127.0.0.1"); p.add_argument("--port",type=int,default=8105); cfg=p.parse_args()
    srv=ThreadingHTTPServer((cfg.host,cfg.port),build_handler()); print(f"Policy Service / 策略服务 -> http://{cfg.host}:{cfg.port}/messages",flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()
if __name__=="__main__": main()

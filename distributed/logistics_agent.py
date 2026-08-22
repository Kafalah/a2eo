#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""A2EO v0.4.4-alpha Logistics Agent / 物流 Agent.

Returns transport options for supplier origins. Route data is demo data only.
按照 origin_id 返回运输价格/时效；全部数据仅用于实验。
"""
from __future__ import annotations

import argparse, json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from common import IMPLEMENTATION_VERSION, make_envelope, uid


def build_handler(cfg: argparse.Namespace):
    routes = {
        "supplier-a-origin": {"transit_hours": cfg.a_hours, "transport_cost": cfg.a_cost},
        "supplier-b-origin": {"transit_hours": cfg.b_hours, "transport_cost": cfg.b_cost},
    }
    class Handler(BaseHTTPRequestHandler):
        server_version = f"A2EO-Logistics/{IMPLEMENTATION_VERSION}"
        def sendj(self, status: int, body: dict[str, Any]) -> None:
            raw=json.dumps(body,ensure_ascii=False).encode(); self.send_response(status)
            self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(raw))); self.end_headers(); self.wfile.write(raw)
        def do_GET(self):  # noqa: N802
            if self.path=="/health": self.sendj(200,{"status":"ok","agent":"logistics-agent","version":IMPLEMENTATION_VERSION}); return
            self.sendj(404,{"error":"NOT_FOUND"})
        def do_POST(self):  # noqa: N802
            if self.path!="/messages": self.sendj(404,{"error":"NOT_FOUND"}); return
            try:
                n=int(self.headers.get("Content-Length","0")); req=json.loads(self.rfile.read(n).decode())
            except Exception as exc: self.sendj(400,{"error":"INVALID_JSON","detail":str(exc)}); return
            if req.get("type")!="transport.option.request": self.sendj(400,{"error":"UNSUPPORTED_MESSAGE_TYPE"}); return
            if cfg.delay_ms: time.sleep(cfg.delay_ms/1000)
            p=req.get("payload") or {}; origin=p.get("origin_id")
            route=routes.get(origin)
            if not route:
                self.sendj(404,{"error":"ROUTE_NOT_FOUND","origin_id":origin}); return
            payload={"transport_option_id":uid("TO"),"origin_id":origin,"destination_id":p.get("destination_id"),"carrier_id":"carrier-demo",
                     "transit_hours":float(route["transit_hours"]),"transport_cost":float(route["transport_cost"]),"currency":"CNY"}
            env=make_envelope(trace_id=req.get("trace_id") or uid("trace"),correlation_id=req.get("correlation_id") or uid("corr"),idem=req.get("idempotency_key") or uid("idem"),
                              kind="response",msg_type="transport.option",sender="logistics-agent",receiver=(req.get("sender") or {}).get("agent_id","factory-agent"),payload=payload)
            print(f"[logistics] {origin} -> ETA={payload['transit_hours']}h cost={payload['transport_cost']} CNY",flush=True)
            self.sendj(200,env)
        def log_message(self,fmt,*args): return
    return Handler


def parse():
    p=argparse.ArgumentParser(description="Logistics Agent / 物流 Agent"); p.add_argument("--host",default="127.0.0.1"); p.add_argument("--port",type=int,default=8104)
    p.add_argument("--a-hours",type=float,default=5); p.add_argument("--a-cost",type=float,default=400)
    p.add_argument("--b-hours",type=float,default=14); p.add_argument("--b-cost",type=float,default=200); p.add_argument("--delay-ms",type=int,default=0)
    return p.parse_args()

def main():
    cfg=parse(); srv=ThreadingHTTPServer((cfg.host,cfg.port),build_handler(cfg)); print(f"Logistics Agent / 物流Agent -> http://{cfg.host}:{cfg.port}/messages",flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()
if __name__=="__main__": main()

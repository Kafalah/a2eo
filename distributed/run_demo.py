#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""One-command launcher for the v0.4.4-alpha distributed demo / 一键启动多 Agent 实验。"""
from __future__ import annotations

import json, socket, subprocess, sys, tempfile, time
from pathlib import Path
from common import wait_health

HERE=Path(__file__).resolve().parent

def free_port():
    s=socket.socket(); s.bind(("127.0.0.1",0)); p=s.getsockname()[1]; s.close(); return p

def start(script,*args):
    return subprocess.Popen([sys.executable,"-u",str(HERE/script),*map(str,args)],cwd=HERE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

def main():
    pa,pb,pl,pp=[free_port() for _ in range(4)]; procs=[]
    try:
        procs.append(start("supplier_agent.py","--port",pa,"--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",320,"--stock",10,"--prep-hours",1))
        procs.append(start("supplier_agent.py","--port",pb,"--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price",280,"--stock",20,"--prep-hours",8))
        procs.append(start("logistics_agent.py","--port",pl,"--a-hours",5,"--a-cost",400,"--b-hours",14,"--b-cost",200))
        procs.append(start("policy_service.py","--port",pp))
        for p in (pa,pb,pl,pp): wait_health(f"http://127.0.0.1:{p}/health")
        audit=HERE.parent/"examples"/"output"/"multi-agent-audit.jsonl"
        cmd=[sys.executable,str(HERE/"factory_coordinator.py"),"--supplier",f"supplier-a=http://127.0.0.1:{pa}/messages","--supplier",f"supplier-b=http://127.0.0.1:{pb}/messages",
             "--logistics-url",f"http://127.0.0.1:{pl}/messages","--policy-url",f"http://127.0.0.1:{pp}/messages","--audit-file",str(audit)]
        cp=subprocess.run(cmd,cwd=HERE,text=True,capture_output=True,timeout=15)
        print(cp.stdout,end=""); return cp.returncode
    finally:
        for p in procs:
            if p.poll() is None: p.terminate()
        for p in procs:
            try: p.wait(timeout=2)
            except: p.kill()

if __name__=="__main__": raise SystemExit(main())

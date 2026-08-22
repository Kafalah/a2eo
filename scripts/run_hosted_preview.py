#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""One-command local hosted preview / 一键本地托管预览。"""
from __future__ import annotations
import os, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; D=ROOT/"distributed"

def port():
    s=socket.socket();s.bind(("127.0.0.1",0));p=s.getsockname()[1];s.close();return p

def wait(url,timeout=8):
    end=time.time()+timeout
    while time.time()<end:
        try:
            with urllib.request.urlopen(url,timeout=.3) as r:
                if r.status==200:return
        except Exception:time.sleep(.05)
    raise RuntimeError(url)

def main():
    pa,pb,pl,pp,pg=[port() for _ in range(5)]; procs=[]
    td=tempfile.TemporaryDirectory(prefix="a2eo-v010-");db=str(Path(td.name)/"preview.db")
    env=os.environ.copy();env.update({"PYTHONPATH":str(ROOT)+os.pathsep+str(ROOT / "src"),"A2EO_API_KEY":"dev-secret-change-me","A2EO_DEFAULT_TENANT":"demo-tenant","A2EO_ADMIN_API_KEY":"dev-admin-change-me","A2EO_TENANT_POLICIES":"{\"demo-tenant\":{\"auto_approval_limit\":5000}}","A2EO_DB_PATH":db,
        "SUPPLIER_A_URL":f"http://127.0.0.1:{pa}/messages","SUPPLIER_B_URL":f"http://127.0.0.1:{pb}/messages",
        "LOGISTICS_URL":f"http://127.0.0.1:{pl}/messages","POLICY_URL":f"http://127.0.0.1:{pp}/messages","A2EO_POLL_INTERVAL":"0.05"})
    def sp(cmd,cwd=ROOT):
        p=subprocess.Popen(cmd,cwd=cwd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);procs.append(p);return p
    try:
        sp([sys.executable,str(D/"supplier_agent.py"),"--port",str(pa),"--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price","320","--stock","10","--prep-hours","1"],D)
        sp([sys.executable,str(D/"supplier_agent.py"),"--port",str(pb),"--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price","280","--stock","20","--prep-hours","8"],D)
        sp([sys.executable,str(D/"logistics_agent.py"),"--port",str(pl),"--a-hours","5","--a-cost","400","--b-hours","14","--b-cost","200"],D)
        sp([sys.executable,str(D/"policy_service.py"),"--port",str(pp)],D)
        for x in (pa,pb,pl,pp):wait(f"http://127.0.0.1:{x}/health")
        sp([sys.executable,"-m","uvicorn","hosted.app:app","--host","127.0.0.1","--port",str(pg)])
        wait(f"http://127.0.0.1:{pg}/healthz")
        sp([sys.executable,"-m","hosted.worker"])
        cp=subprocess.run([sys.executable,str(ROOT/"scripts"/"smoke_test_hosted.py"),"--base-url",f"http://127.0.0.1:{pg}"],cwd=ROOT,env=env,capture_output=True,text=True,timeout=20)
        print(cp.stdout);print(cp.stderr,file=sys.stderr)
        raise SystemExit(cp.returncode)
    finally:
        for p in reversed(procs):
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=2)
                except: p.kill()
        td.cleanup()
if __name__=="__main__":main()

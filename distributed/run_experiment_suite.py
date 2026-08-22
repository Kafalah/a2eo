#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""v0.4.4-alpha experiment suite / 多 Agent 实验场景套件.
Starts real local HTTP processes for every scenario and writes JSON results.
"""
from __future__ import annotations
import json, socket, subprocess, sys, time
from pathlib import Path
from common import wait_health

HERE=Path(__file__).resolve().parent; ROOT=HERE.parent; OUT=ROOT/"examples"/"output"

def port():
    s=socket.socket();s.bind(("127.0.0.1",0));p=s.getsockname()[1];s.close();return p

def spawn(script,p,*args):
    return subprocess.Popen([sys.executable,"-u",str(HERE/script),"--port",str(p),*map(str,args)],cwd=HERE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)

def scenario(name, a_args, b_args, log_args, factory_args=(), b_down=False, log_down=False):
    pa,pb,pl,pp=[port() for _ in range(4)]; ps=[]
    try:
        ps.append(spawn("supplier_agent.py",pa,"--supplier-id","supplier-a","--origin-id","supplier-a-origin",*a_args)); wait_health(f"http://127.0.0.1:{pa}/health")
        if not b_down:
            ps.append(spawn("supplier_agent.py",pb,"--supplier-id","supplier-b","--origin-id","supplier-b-origin",*b_args)); wait_health(f"http://127.0.0.1:{pb}/health")
        if not log_down:
            ps.append(spawn("logistics_agent.py",pl,*log_args)); wait_health(f"http://127.0.0.1:{pl}/health")
        ps.append(spawn("policy_service.py",pp)); wait_health(f"http://127.0.0.1:{pp}/health")
        audit=OUT/f"v043-{name}-audit.jsonl"
        cp=subprocess.run([sys.executable,str(HERE/"factory_coordinator.py"),
            "--supplier",f"supplier-a=http://127.0.0.1:{pa}/messages","--supplier",f"supplier-b=http://127.0.0.1:{pb}/messages",
            "--logistics-url",f"http://127.0.0.1:{pl}/messages","--policy-url",f"http://127.0.0.1:{pp}/messages","--audit-file",str(audit),"--json",*map(str,factory_args)],cwd=HERE,capture_output=True,text=True,timeout=12,check=True)
        d=json.loads(cp.stdout); d["scenario"]=name; return d
    finally:
        for x in ps:
            if x.poll() is None:x.terminate()
        for x in ps:
            try:x.wait(timeout=1)
            except: x.kill()

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    common_a=("--unit-price",320,"--stock",10,"--prep-hours",1)
    common_b=("--unit-price",280,"--stock",20,"--prep-hours",8)
    default_log=("--a-hours",5,"--a-cost",400,"--b-hours",14,"--b-cost",200)
    cases=[
      ("S01_deadline_beats_price", common_a, common_b, default_log, (), False, False),
      ("S02_cheapest_feasible_wins", common_a, ("--unit-price",280,"--stock",20,"--prep-hours",1), ("--a-hours",5,"--a-cost",400,"--b-hours",2,"--b-cost",100), (), False, False),
      ("S03_human_approval", common_a, common_b, default_log, ("--auto-approval-limit",500), False, False),
      ("S04_supplier_b_down", common_a, common_b, default_log, (), True, False),
      ("S05_budget_no_plan", common_a, common_b, default_log, ("--max-total-cost",500), False, False),
      ("S06_logistics_down", common_a, common_b, default_log, (), False, True),
    ]
    results=[]
    for c in cases:
        print(f"Running / 正在运行: {c[0]}",flush=True); results.append(scenario(*c))
    path=OUT/"v043-experiment-suite.json"; path.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print("\nSummary / 汇总")
    for d in results:
        s=d.get("selected_plan");print(f"- {d['scenario']}: {d['overall_decision']}; selected={s and s['supplier_id']}; failures={len(d['failures'])}")
    print(f"\nSaved / 已保存: {path}")
if __name__=="__main__": main()

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import unittest
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/"distributed"

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0)); return s.getsockname()[1]

def wait(port, proc=None, timeout=10):
    end=time.time()+timeout; last=None
    while time.time()<end:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"service {port} exited before healthy (rc={proc.returncode})")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health",timeout=.3) as r:
                if r.status==200:return
        except Exception as exc:
            last=exc; time.sleep(.05)
    raise RuntimeError(f"service {port} not healthy within {timeout}s; last={last!r}")

class Proc:
    def __init__(self, script, *args):
        self.port=free_port()
        self.p=subprocess.Popen([sys.executable,"-u",str(D/script),"--port",str(self.port),*map(str,args)],cwd=D,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
        try:
            wait(self.port, self.p)
        except Exception:
            self.close()
            raise
    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:self.p.wait(timeout=2)
            except subprocess.TimeoutExpired:self.p.kill();self.p.wait(timeout=2)
        if self.p.stdout:self.p.stdout.close()
        if self.p.stderr:self.p.stderr.close()

class MultiAgentTests(unittest.TestCase):
    def setUp(self): self.ps=[]
    def tearDown(self):
        for p in reversed(self.ps):p.close()
    def start(self,script,*args):
        p=Proc(script,*args);self.ps.append(p);return p
    def run_factory(self,sa,sb,log,pol,*extra):
        cp=subprocess.run([sys.executable,str(D/"factory_coordinator.py"),
            "--supplier",f"supplier-a=http://127.0.0.1:{sa}/messages",
            "--supplier",f"supplier-b=http://127.0.0.1:{sb}/messages",
            "--logistics-url",f"http://127.0.0.1:{log}/messages","--policy-url",f"http://127.0.0.1:{pol}/messages","--json",*map(str,extra)],
            cwd=D,capture_output=True,text=True,timeout=12,check=True)
        return json.loads(cp.stdout)
    def defaults(self,*,b_extra=(),log_extra=()):
        a=self.start("supplier_agent.py","--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",320,"--stock",10,"--prep-hours",1)
        b=self.start("supplier_agent.py","--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price",280,"--stock",20,"--prep-hours",8,*b_extra)
        l=self.start("logistics_agent.py","--a-hours",5,"--a-cost",400,"--b-hours",14,"--b-cost",200,*log_extra)
        p=self.start("policy_service.py")
        return a,b,l,p

    def test_default_selects_supplier_a_due_deadline(self):
        a,b,l,p=self.defaults();d=self.run_factory(a.port,b.port,l.port,p.port)
        self.assertEqual(d["overall_decision"],"ACCEPT");self.assertEqual(d["selected_plan"]["supplier_id"],"supplier-a")
        by={x["supplier_id"]:x for x in d["candidates"]}
        self.assertEqual(by["supplier-b"]["policy"]["decision"],"REJECT")
        self.assertIn("DEADLINE_MISSED",by["supplier-b"]["policy"]["reason_codes"])

    def test_cheapest_feasible_supplier_b_selected(self):
        a=self.start("supplier_agent.py","--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",320,"--prep-hours",1)
        b=self.start("supplier_agent.py","--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price",280,"--prep-hours",1)
        l=self.start("logistics_agent.py","--a-hours",5,"--a-cost",400,"--b-hours",2,"--b-cost",100)
        p=self.start("policy_service.py")
        d=self.run_factory(a.port,b.port,l.port,p.port)
        self.assertEqual(d["selected_plan"]["supplier_id"],"supplier-b")
        self.assertEqual(d["selected_plan"]["policy"]["calculated"]["total_cost"],660.0)

    def test_budget_rejects_all(self):
        a,b,l,p=self.defaults();d=self.run_factory(a.port,b.port,l.port,p.port,"--max-total-cost",500)
        self.assertEqual(d["overall_decision"],"NO_FEASIBLE_PLAN")
        self.assertTrue(all(x["policy"]["decision"]=="REJECT" for x in d["candidates"]))

    def test_human_approval_path(self):
        a,b,l,p=self.defaults();d=self.run_factory(a.port,b.port,l.port,p.port,"--auto-approval-limit",500)
        self.assertEqual(d["overall_decision"],"HUMAN_APPROVAL");self.assertEqual(d["selected_plan"]["supplier_id"],"supplier-a")

    def test_unapproved_supplier_excluded(self):
        a=self.start("supplier_agent.py","--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",500,"--prep-hours",1)
        b=self.start("supplier_agent.py","--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price",100,"--prep-hours",1,"--unapproved")
        l=self.start("logistics_agent.py","--a-hours",2,"--a-cost",100,"--b-hours",1,"--b-cost",50)
        p=self.start("policy_service.py")
        d=self.run_factory(a.port,b.port,l.port,p.port)
        self.assertEqual(d["selected_plan"]["supplier_id"],"supplier-a")
        by={x["supplier_id"]:x for x in d["candidates"]}; self.assertIn("SUPPLIER_NOT_APPROVED",by["supplier-b"]["policy"]["reason_codes"])

    def test_one_supplier_down_degrades_gracefully(self):
        a=self.start("supplier_agent.py","--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",320,"--prep-hours",1)
        dead=free_port()
        l=self.start("logistics_agent.py","--a-hours",5,"--a-cost",400,"--b-hours",2,"--b-cost",100);p=self.start("policy_service.py")
        d=self.run_factory(a.port,dead,l.port,p.port)
        self.assertEqual(d["overall_decision"],"ACCEPT");self.assertEqual(d["selected_plan"]["supplier_id"],"supplier-a")
        self.assertEqual(len(d["failures"]),1);self.assertEqual(d["failures"][0]["stage"],"rfq")

    def test_supplier_timeout_falls_back_to_other_supplier(self):
        a=self.start("supplier_agent.py","--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",320,"--prep-hours",1)
        b=self.start("supplier_agent.py","--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price",100,"--prep-hours",1,"--delay-ms",1200)
        l=self.start("logistics_agent.py","--a-hours",5,"--a-cost",400,"--b-hours",1,"--b-cost",50);p=self.start("policy_service.py")
        d=self.run_factory(a.port,b.port,l.port,p.port,"--timeout",0.25)
        self.assertEqual(d["overall_decision"],"ACCEPT");self.assertEqual(d["selected_plan"]["supplier_id"],"supplier-a")
        self.assertTrue(any(x["supplier_id"]=="supplier-b" and x["stage"]=="rfq" for x in d["failures"]))

    def test_logistics_down_fails_closed(self):
        a=self.start("supplier_agent.py","--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",320,"--prep-hours",1)
        b=self.start("supplier_agent.py","--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price",280,"--prep-hours",1)
        dead_log=free_port(); p=self.start("policy_service.py")
        d=self.run_factory(a.port,b.port,dead_log,p.port,"--timeout",0.25)
        self.assertEqual(d["overall_decision"],"NO_FEASIBLE_PLAN")
        self.assertEqual(len([x for x in d["failures"] if x["stage"]=="transport"]),2)

    def test_policy_down_fails_closed(self):
        a=self.start("supplier_agent.py","--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price",320,"--prep-hours",1)
        b=self.start("supplier_agent.py","--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price",280,"--prep-hours",1)
        l=self.start("logistics_agent.py","--a-hours",2,"--a-cost",100,"--b-hours",2,"--b-cost",100); dead_policy=free_port()
        d=self.run_factory(a.port,b.port,l.port,dead_policy,"--timeout",0.25)
        self.assertEqual(d["overall_decision"],"NO_FEASIBLE_PLAN")
        self.assertEqual(len([x for x in d["failures"] if x["stage"]=="policy"]),2)

    def test_trace_id_is_shared_across_candidates(self):
        a,b,l,p=self.defaults();d=self.run_factory(a.port,b.port,l.port,p.port)
        self.assertTrue(d["trace_id"].startswith("trace-"));self.assertGreaterEqual(len(d["candidates"]),2)

if __name__=="__main__": unittest.main(verbosity=2)

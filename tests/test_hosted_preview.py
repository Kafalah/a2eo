# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import httpx

ROOT=Path(__file__).resolve().parents[1]; D=ROOT/"distributed"

def free_port():
    s=socket.socket();s.bind(("127.0.0.1",0));p=s.getsockname()[1];s.close();return p

def wait(url,timeout=8):
    end=time.time()+timeout
    while time.time()<end:
        try:
            r=httpx.get(url,timeout=.3)
            if r.status_code==200:return
        except Exception:time.sleep(.05)
    raise RuntimeError(f"not healthy: {url}")

class HostedPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td=tempfile.TemporaryDirectory(prefix="a2eo-hosted-test-");cls.ps=[]
        cls.pa,cls.pb,cls.pl,cls.pp,cls.pg=[free_port() for _ in range(5)]
        cls.env=os.environ.copy();cls.env.update({"PYTHONPATH":str(ROOT),"A2EO_API_KEY":"legacy-test-secret","A2EO_API_KEYS":"{\"tenant-a\":\"tenant-a-secret\",\"tenant-b\":\"tenant-b-secret\"}","A2EO_ADMIN_API_KEY":"admin-test-secret","A2EO_TENANT_POLICIES":"{\"tenant-a\":{\"auto_approval_limit\":5000},\"tenant-b\":{\"auto_approval_limit\":500}}","A2EO_ALLOWED_AGENT_HOSTS":"127.0.0.1,localhost","A2EO_DB_PATH":str(Path(cls.td.name)/"test.db"),
          "SUPPLIER_A_URL":f"http://127.0.0.1:{cls.pa}/messages","SUPPLIER_B_URL":f"http://127.0.0.1:{cls.pb}/messages",
          "LOGISTICS_URL":f"http://127.0.0.1:{cls.pl}/messages","POLICY_URL":f"http://127.0.0.1:{cls.pp}/messages","A2EO_POLL_INTERVAL":"0.03","A2EO_RETRY_BASE_DELAY":"0.01"})
        def sp(cmd,cwd=ROOT):
            p=subprocess.Popen(cmd,cwd=cwd,env=cls.env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);cls.ps.append(p);return p
        sp([sys.executable,str(D/"supplier_agent.py"),"--port",str(cls.pa),"--supplier-id","supplier-a","--origin-id","supplier-a-origin","--unit-price","320","--stock","10","--prep-hours","1"],D)
        sp([sys.executable,str(D/"supplier_agent.py"),"--port",str(cls.pb),"--supplier-id","supplier-b","--origin-id","supplier-b-origin","--unit-price","280","--stock","20","--prep-hours","8"],D)
        sp([sys.executable,str(D/"logistics_agent.py"),"--port",str(cls.pl),"--a-hours","5","--a-cost","400","--b-hours","14","--b-cost","200"],D)
        sp([sys.executable,str(D/"policy_service.py"),"--port",str(cls.pp)],D)
        for p in (cls.pa,cls.pb,cls.pl,cls.pp): wait(f"http://127.0.0.1:{p}/health")
        sp([sys.executable,"-m","uvicorn","hosted.app:app","--host","127.0.0.1","--port",str(cls.pg)])
        wait(f"http://127.0.0.1:{cls.pg}/healthz")
        sp([sys.executable,"-m","hosted.worker"])
        cls.base=f"http://127.0.0.1:{cls.pg}";cls.auth={"X-API-Key":"tenant-a-secret","X-Tenant-Id":"tenant-a"};cls.auth_b={"X-API-Key":"tenant-b-secret","X-Tenant-Id":"tenant-b"};cls.admin={"X-Admin-Key":"admin-test-secret"}

    @classmethod
    def tearDownClass(cls):
        for p in reversed(cls.ps):
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=2)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=2)
        cls.td.cleanup()

    def create(self, auth=None, **overrides):
        body={"part_number":"6205-2RS","quantity":2,"deadline_hours":8,"max_total_cost":2000,"destination_id":"plant-a"};body.update(overrides)
        r=httpx.post(self.base+"/v1/tasks/procurement",headers=auth or self.auth,json=body,timeout=3);self.assertEqual(r.status_code,202);return r.json()

    def wait_task(self, tid, states=None, auth=None):
        states=states or {"TASK_STATE_COMPLETED","TASK_STATE_INPUT_REQUIRED","TASK_STATE_FAILED","TASK_STATE_REJECTED"}
        for _ in range(120):
            r=httpx.get(self.base+f"/v1/tasks/{tid}",headers=auth or self.auth,timeout=2);self.assertEqual(r.status_code,200);t=r.json()
            if t["state"] in states:return t
            time.sleep(.05)
        self.fail("task timeout")

    def test_01_unauthorized(self):
        r=httpx.get(self.base+"/v1/agents",timeout=2);self.assertEqual(r.status_code,401)

    def test_02_happy_async_task_and_events(self):
        t=self.create();self.assertEqual(t["state"],"TASK_STATE_SUBMITTED")
        done=self.wait_task(t["task_id"]);self.assertEqual(done["state"],"TASK_STATE_COMPLETED");self.assertEqual(done["result"]["outcome"],"ACCEPT")
        self.assertEqual(done["result"]["selected_plan"]["supplier_id"],"supplier-a")
        ev=httpx.get(self.base+f"/v1/tasks/{t['task_id']}/events",headers=self.auth).json()["items"]
        kinds={x["type"] for x in ev};self.assertIn("task.submitted",kinds);self.assertIn("task.working",kinds);self.assertIn("policy.receive",kinds)

    def test_03_idempotency_reuses_task(self):
        h=dict(self.auth);h["Idempotency-Key"]="idem-hosted-001";body={"part_number":"6205-2RS","quantity":2,"deadline_hours":8,"max_total_cost":2000,"destination_id":"plant-a"}
        a=httpx.post(self.base+"/v1/tasks/procurement",headers=h,json=body).json();b=httpx.post(self.base+"/v1/tasks/procurement",headers=h,json=body).json()
        self.assertEqual(a["task_id"],b["task_id"]);self.assertTrue(b["idempotent_replay"])

    def test_04_human_approval(self):
        t=self.create(auth=self.auth_b);mid=self.wait_task(t["task_id"],auth=self.auth_b);self.assertEqual(mid["state"],"TASK_STATE_INPUT_REQUIRED")
        r=httpx.post(self.base+f"/v1/tasks/{t['task_id']}/approve",headers=self.auth_b,json={"note":"approved in test"});self.assertEqual(r.status_code,200)
        done=r.json();self.assertEqual(done["state"],"TASK_STATE_COMPLETED");self.assertEqual(done["result"]["human_approval"]["decision"],"APPROVED")

    def test_05_human_rejection(self):
        t=self.create(auth=self.auth_b);self.wait_task(t["task_id"],auth=self.auth_b)
        r=httpx.post(self.base+f"/v1/tasks/{t['task_id']}/reject",headers=self.auth_b,json={"note":"risk too high"});self.assertEqual(r.status_code,200);self.assertEqual(r.json()["state"],"TASK_STATE_REJECTED")

    def test_06_no_feasible_plan_is_business_completion(self):
        t=self.create(max_total_cost=500);done=self.wait_task(t["task_id"]);self.assertEqual(done["state"],"TASK_STATE_COMPLETED");self.assertEqual(done["result"]["outcome"],"NO_FEASIBLE_PLAN")

    def test_07_tenant_isolation(self):
        t=self.create()
        # A valid tenant-b credential cannot see tenant-a tasks.
        r=httpx.get(self.base+f"/v1/tasks/{t['task_id']}",headers=self.auth_b);self.assertEqual(r.status_code,404)
        # Tenant-a key cannot simply claim to be tenant-b.
        forged={"X-API-Key":"tenant-a-secret","X-Tenant-Id":"tenant-b"}
        r=httpx.get(self.base+"/v1/tasks",headers=forged);self.assertEqual(r.status_code,401)

    def test_08_agent_registry(self):
        # Tenant credential is not an Agent-registry admin credential.
        self.assertEqual(httpx.get(self.base+"/v1/agents",headers=self.auth).status_code,401)
        items=httpx.get(self.base+"/v1/agents",headers=self.admin).json()["items"];self.assertGreaterEqual(len(items),4)
        r=httpx.post(self.base+"/v1/agents",headers=self.admin,json={"agent_id":"supplier-c","role":"supplier","endpoint":"http://127.0.0.1:9/messages","enabled":False,"metadata":{"note":"test disabled"}})
        self.assertEqual(r.status_code,200);self.assertFalse(r.json()["enabled"])
        # SSRF boundary: a non-allowlisted host cannot be registered even by admin.
        bad=httpx.post(self.base+"/v1/agents",headers=self.admin,json={"agent_id":"evil","role":"supplier","endpoint":"http://169.254.169.254/latest/meta-data","enabled":True})
        self.assertEqual(bad.status_code,400)

    def test_09_validation(self):
        r=httpx.post(self.base+"/v1/tasks/procurement",headers=self.auth,json={"part_number":"","quantity":0,"deadline_hours":0,"max_total_cost":-1})
        self.assertEqual(r.status_code,422)
        # Security policy fields are server-controlled; caller cannot inject them.
        extra=httpx.post(self.base+"/v1/tasks/procurement",headers=self.auth,json={"part_number":"6205-2RS","quantity":2,"deadline_hours":8,"max_total_cost":2000,"destination_id":"plant-a","auto_approval_limit":999999999})
        self.assertEqual(extra.status_code,422)

    def test_10_list_tasks(self):
        self.create()
        r=httpx.get(self.base+"/v1/tasks?limit=10",headers=self.auth);self.assertEqual(r.status_code,200);self.assertGreaterEqual(len(r.json()["items"]),1)

    def test_11_cancel_input_required(self):
        t=self.create(auth=self.auth_b);mid=self.wait_task(t["task_id"],auth=self.auth_b);self.assertEqual(mid["state"],"TASK_STATE_INPUT_REQUIRED")
        r=httpx.post(self.base+f"/v1/tasks/{t['task_id']}/cancel",headers=self.auth_b,json={"note":"cancel test"});self.assertEqual(r.status_code,200);self.assertEqual(r.json()["state"],"TASK_STATE_CANCELED")

    def test_12_idempotency_key_body_conflict(self):
        h=dict(self.auth);h["Idempotency-Key"]="idem-conflict-001"
        body={"part_number":"6205-2RS","quantity":2,"deadline_hours":8,"max_total_cost":2000,"destination_id":"plant-a"}
        a=httpx.post(self.base+"/v1/tasks/procurement",headers=h,json=body);self.assertEqual(a.status_code,202)
        body["quantity"]=99
        b=httpx.post(self.base+"/v1/tasks/procurement",headers=h,json=body);self.assertEqual(b.status_code,409);self.assertEqual(b.json()["error"]["code"],"IDEMPOTENCY_CONFLICT")

    def test_13_hosted_event_hash_chain(self):
        t=self.create();self.wait_task(t["task_id"])
        r=httpx.get(self.base+f"/v1/tasks/{t['task_id']}/events",headers=self.auth);self.assertEqual(r.status_code,200);self.assertTrue(r.json()["chain_valid"])

    def test_14_supplier_cannot_self_assert_approval(self):
        # Buyer-controlled registry marks supplier-a unapproved even though the supplier response self-asserts approved_supplier=true.
        endpoint=f"http://127.0.0.1:{self.pa}/messages"
        r=httpx.post(self.base+"/v1/agents",headers=self.admin,json={"agent_id":"supplier-a","role":"supplier","endpoint":endpoint,"enabled":True,"metadata":{"approved_supplier":False}})
        self.assertEqual(r.status_code,200)
        try:
            t=self.create();done=self.wait_task(t["task_id"]);self.assertEqual(done["result"]["outcome"],"NO_FEASIBLE_PLAN")
            a=[c for c in done["result"]["candidates"] if c["supplier_id"]=="supplier-a"][0]
            self.assertIn("SUPPLIER_NOT_APPROVED",a["policy"]["reason_codes"])
        finally:
            httpx.post(self.base+"/v1/agents",headers=self.admin,json={"agent_id":"supplier-a","role":"supplier","endpoint":endpoint,"enabled":True,"metadata":{"approved_supplier":True}})

if __name__=="__main__":unittest.main(verbosity=2)

#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
import argparse, json, time
import httpx


def main():
    p=argparse.ArgumentParser();p.add_argument("--base-url",default="http://127.0.0.1:8080");p.add_argument("--api-key",default="dev-secret-change-me");a=p.parse_args()
    h={"X-API-Key":a.api_key,"X-Tenant-Id":"demo-tenant","Idempotency-Key":"smoke-uc001-001"}
    req={"part_number":"6205-2RS","quantity":2,"deadline_hours":8,"max_total_cost":2000,"currency":"CNY","destination_id":"plant-a"}
    with httpx.Client(timeout=3) as c:
        r=c.post(a.base_url+"/v1/tasks/procurement",headers=h,json=req);r.raise_for_status();task=r.json();tid=task["task_id"]
        print("Created / 已创建:",tid)
        for _ in range(80):
            t=c.get(a.base_url+f"/v1/tasks/{tid}",headers={"X-API-Key":a.api_key,"X-Tenant-Id":"demo-tenant"}).json()
            print("State / 状态:",t["state"])
            if t["state"] in {"TASK_STATE_COMPLETED","TASK_STATE_INPUT_REQUIRED","TASK_STATE_FAILED","TASK_STATE_REJECTED"}:
                print(json.dumps(t,ensure_ascii=False,indent=2));return
            time.sleep(.1)
    raise SystemExit("timeout waiting task")
if __name__=="__main__":main()

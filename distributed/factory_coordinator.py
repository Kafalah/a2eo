#!/usr/bin/env python3
# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""Factory Coordinator Agent / 工厂采购协调 Agent.

Parallel RFQ -> logistics options -> deterministic policy -> best executable plan.
并行询价 -> 分别询运 -> 策略判断 -> 选择最优可执行方案。
"""
from __future__ import annotations

import argparse, json, sys, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
from common import IMPLEMENTATION_VERSION, AuditJournal, make_envelope, post_json, uid


def send(url: str, msg: dict[str, Any], timeout: float, audit: AuditJournal, phase: str) -> tuple[dict[str, Any] | None, str | None]:
    audit.record(f"{phase}.send",trace_id=msg["trace_id"],detail={"url":url,"type":msg["type"],"message_id":msg["message_id"]})
    try:
        r=post_json(url,msg,timeout=timeout); audit.record(f"{phase}.receive",trace_id=msg["trace_id"],detail={"url":url,"type":r.get("type"),"message_id":r.get("message_id")}); return r,None
    except Exception as exc:
        audit.record(f"{phase}.error",trace_id=msg["trace_id"],detail={"url":url,"error":repr(exc)}); return None,repr(exc)


def main() -> int:
    p=argparse.ArgumentParser(description="A2EO v0.4.5-alpha Factory Coordinator / 工厂采购协调Agent")
    p.add_argument("--supplier",action="append",required=True,help="id=url, repeatable / 可重复")
    p.add_argument("--logistics-url",required=True); p.add_argument("--policy-url",required=True)
    p.add_argument("--part",default="6205-2RS"); p.add_argument("--quantity",type=int,default=2); p.add_argument("--deadline-hours",type=float,default=8)
    p.add_argument("--max-total-cost",type=float,default=2000); p.add_argument("--auto-approval-limit",type=float,default=5000)
    p.add_argument("--destination",default="plant-a"); p.add_argument("--timeout",type=float,default=2.0); p.add_argument("--audit-file")
    p.add_argument("--json",action="store_true")
    a=p.parse_args(); suppliers={x.split("=",1)[0]:x.split("=",1)[1] for x in a.supplier}
    trace=uid("trace"); corr=uid("MR"); audit=AuditJournal(a.audit_file)
    constraints={"part_number":a.part,"quantity":a.quantity,"deadline_hours":a.deadline_hours,"max_total_cost":a.max_total_cost,"auto_approval_limit":a.auto_approval_limit,"destination_id":a.destination}
    audit.record("workflow.start",trace_id=trace,detail=constraints)

    # 1) Parallel RFQ / 并行询价
    quote_results=[]
    def rfq_one(item):
        sid,url=item; rfq=uid("RFQ")
        msg=make_envelope(trace_id=trace,correlation_id=corr,idem=f"{corr}:rfq:{sid}",kind="command",msg_type="rfq.request",sender="factory-agent",receiver=sid,
                          payload={"rfq_id":rfq,"part_number":a.part,"quantity":a.quantity,"destination_id":a.destination})
        r,e=send(url,msg,a.timeout,audit,"rfq"); return sid,r,e
    with ThreadPoolExecutor(max_workers=max(1,len(suppliers))) as ex:
        futs=[ex.submit(rfq_one,x) for x in suppliers.items()]
        for f in as_completed(futs): quote_results.append(f.result())

    candidates=[]; failures=[]
    # 2) Logistics + policy for each returned quote / 每个报价分别询运并策略判断
    for sid,qr,err in quote_results:
        if err or not qr:
            failures.append({"supplier_id":sid,"stage":"rfq","error":err}); continue
        q=qr.get("payload",{})
        tm=make_envelope(trace_id=trace,correlation_id=corr,idem=f"{corr}:transport:{sid}",kind="command",msg_type="transport.option.request",sender="factory-agent",receiver="logistics-agent",
                         payload={"origin_id":q.get("origin_id"),"destination_id":a.destination,"part_number":a.part,"quantity":a.quantity,"supplier_id":sid})
        tr,te=send(a.logistics_url,tm,a.timeout,audit,"transport")
        if te or not tr:
            failures.append({"supplier_id":sid,"stage":"transport","error":te}); continue
        pm=make_envelope(trace_id=trace,correlation_id=corr,idem=f"{corr}:policy:{sid}",kind="command",msg_type="procurement.plan.evaluate",sender="factory-agent",receiver="policy-service",
                         payload={"quote":q,"transport":tr.get("payload",{}),"constraints":constraints})
        pr,pe=send(a.policy_url,pm,a.timeout,audit,"policy")
        if pe or not pr:
            failures.append({"supplier_id":sid,"stage":"policy","error":pe}); continue
        candidates.append({"supplier_id":sid,"quote":q,"transport":tr.get("payload",{}),"policy":pr.get("payload",{})})

    # Ranking: ACCEPT before HUMAN_APPROVAL; REJECT excluded. Then cost, ETA.
    rank={"ACCEPT":0,"HUMAN_APPROVAL":1}
    eligible=[c for c in candidates if c["policy"].get("decision") in rank]
    eligible.sort(key=lambda c:(rank[c["policy"]["decision"]],c["policy"]["calculated"]["total_cost"],c["policy"]["calculated"]["eta_hours"],c["supplier_id"]))
    selected=eligible[0] if eligible else None
    overall=(selected["policy"]["decision"] if selected else "NO_FEASIBLE_PLAN")
    report={"version":IMPLEMENTATION_VERSION,"trace_id":trace,"material_requirement_id":corr,"constraints":constraints,
            "candidates":sorted(candidates,key=lambda x:x["supplier_id"]),"failures":failures,"selected_plan":selected,"overall_decision":overall}
    audit.record("workflow.finish",trace_id=trace,detail={"overall_decision":overall,"selected_supplier":selected and selected["supplier_id"]})
    if a.json: print(json.dumps(report,ensure_ascii=False,indent=2))
    else:
        print("="*76); print("A2EO v0.4.5-alpha Multi-Agent Result / 多Agent协同结果"); print("="*76)
        for c in sorted(candidates,key=lambda x:x["supplier_id"]):
            calc=c["policy"]["calculated"]; print(f"{c['supplier_id']}: goods={c['quote']['goods_cost']} + freight={c['transport']['transport_cost']} = {calc['total_cost']} CNY; ETA={calc['eta_hours']}h; {c['policy']['decision']}")
        for f in failures: print(f"{f['supplier_id']}: FAILED at {f['stage']} / 在{f['stage']}阶段失败")
        print(f"\nFinal / 最终: {overall}")
        if selected: print(f"Selected / 选中供应商: {selected['supplier_id']}")
        print(f"Trace ID / 链路追踪ID: {trace}")
    return 0

if __name__=="__main__": raise SystemExit(main())

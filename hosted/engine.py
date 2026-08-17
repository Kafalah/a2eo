# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from .client import post_json_retry
from .config import Settings
from .models import TaskState
from .protocol import EnvelopeValidationError, envelope, uid, validate_response_envelope
from .store import LeaseLost, StateConflict, Store


class Engine:
    def __init__(self, store: Store, settings: Settings): self.store=store; self.settings=settings

    async def _call(self, task_id: str, endpoint: str, msg: dict[str, Any], stage: str,
                    *, expected_sender: str, expected_type: str, worker_id: str | None = None,
                    lease_token: int | None = None) -> tuple[dict[str, Any] | None, str | None]:
        if worker_id is not None and lease_token is not None:
            self.store.assert_lease(task_id,worker_id,lease_token)
        self.store.event(task_id,f"{stage}.send",{"endpoint":endpoint,"message_id":msg["message_id"],"type":msg["type"]})
        try:
            r=await post_json_retry(endpoint,msg,timeout=self.settings.request_timeout,attempts=self.settings.retry_attempts,base_delay=self.settings.retry_base_delay)
            if worker_id is not None and lease_token is not None:
                self.store.assert_lease(task_id,worker_id,lease_token)
            validate_response_envelope(
                r,
                request=msg,
                expected_sender=expected_sender,
                expected_type=expected_type,
                max_age_seconds=self.settings.response_max_age_seconds,
            )
            mid = str(r["message_id"])
            if not self.store.record_remote_message(task_id, mid, expected_sender):
                raise EnvelopeValidationError("REMOTE_MESSAGE_REPLAY")
            self.store.event(task_id,f"{stage}.receive",{"endpoint":endpoint,"message_id":mid,"type":r.get("type"),"sender":expected_sender})
            return r,None
        except LeaseLost:
            raise
        except Exception as exc:
            self.store.event(task_id,f"{stage}.error",{"endpoint":endpoint,"error":repr(exc),"expected_sender":expected_sender,"expected_type":expected_type})
            return None,repr(exc)

    async def process(self, task: dict[str, Any]) -> None:
        tid=task["task_id"]; trace=task["trace_id"]; req=task["request"]; corr=uid("MR")
        fence = {"worker_id": task.get("worker_id"), "lease_token": task.get("lease_token")} if task.get("worker_id") else {}
        call_fence = {"worker_id": task.get("worker_id"), "lease_token": task.get("lease_token")} if task.get("worker_id") else {}
        suppliers=self.store.list_agents("supplier",enabled_only=True)
        logistics=self.store.list_agents("logistics",enabled_only=True)
        policies=self.store.list_agents("policy",enabled_only=True)
        if not suppliers or not logistics or not policies:
            self.store.set_state(tid,TaskState.FAILED,error={"code":"DEPENDENCY_CONFIGURATION_MISSING"},detail={"suppliers":len(suppliers),"logistics":len(logistics),"policies":len(policies)},expected_states={TaskState.WORKING},**fence)
            return
        log=logistics[0]; pol=policies[0]
        tenant_policy = self.settings.tenant_policies.get(task["tenant_id"], {})
        auto_approval_limit = float(tenant_policy.get("auto_approval_limit", self.settings.default_auto_approval_limit))
        submitted_at = datetime.fromisoformat(task["created_at"].replace("Z", "+00:00")).astimezone(timezone.utc)
        required_delivery_at = submitted_at + timedelta(hours=float(req["deadline_hours"]))
        constraints={k:req[k] for k in ("part_number","quantity","deadline_hours","max_total_cost","currency","destination_id")}
        constraints["auto_approval_limit"] = auto_approval_limit
        constraints["submitted_at"] = submitted_at.isoformat().replace("+00:00", "Z")
        constraints["required_delivery_at"] = required_delivery_at.isoformat().replace("+00:00", "Z")
        self.store.event(tid,"workflow.start",{"supplier_count":len(suppliers),"constraints":constraints})

        async def rfq_one(a: dict[str, Any]):
            sid=a["agent_id"]
            m=envelope(trace_id=trace,correlation_id=corr,idem=f"{tid}:rfq:{sid}",kind="command",msg_type="rfq.request",sender="hosted-factory-coordinator",receiver=sid,
                       payload={"rfq_id":uid("RFQ"),"part_number":req["part_number"],"quantity":req["quantity"],"destination_id":req["destination_id"]})
            r,e=await self._call(tid,a["endpoint"],m,"rfq",expected_sender=sid,expected_type="rfq.quote",**call_fence); return sid,r,e
        quotes=await asyncio.gather(*(rfq_one(a) for a in suppliers))

        candidates=[]; failures=[]
        for sid,qr,err in quotes:
            if err or not qr: failures.append({"supplier_id":sid,"stage":"rfq","error":err}); continue
            q=qr.get("payload",{})
            if q.get("supplier_id") != sid or q.get("part_number") != req["part_number"]:
                failures.append({"supplier_id":sid,"stage":"rfq","error":"QUOTE_IDENTITY_OR_PART_MISMATCH"}); continue
            tm=envelope(trace_id=trace,correlation_id=corr,idem=f"{tid}:transport:{sid}",kind="command",msg_type="transport.option.request",sender="hosted-factory-coordinator",receiver=log["agent_id"],
                        payload={"origin_id":q.get("origin_id"),"destination_id":req["destination_id"],"part_number":req["part_number"],"quantity":req["quantity"],"supplier_id":sid})
            tr,te=await self._call(tid,log["endpoint"],tm,"transport",expected_sender=log["agent_id"],expected_type="transport.option",**call_fence)
            if te or not tr: failures.append({"supplier_id":sid,"stage":"transport","error":te}); continue
            supplier_record = next((a for a in suppliers if a["agent_id"] == sid), None) or {}
            trusted_supplier = {
                "agent_id": sid,
                "approved": bool((supplier_record.get("metadata") or {}).get("approved_supplier", False)),
            }
            pm=envelope(trace_id=trace,correlation_id=corr,idem=f"{tid}:policy:{sid}",kind="command",msg_type="procurement.plan.evaluate",sender="hosted-factory-coordinator",receiver=pol["agent_id"],
                        payload={"quote":q,"transport":tr.get("payload",{}),"constraints":constraints,"trusted_supplier":trusted_supplier})
            pr,pe=await self._call(tid,pol["endpoint"],pm,"policy",expected_sender=pol["agent_id"],expected_type="policy.decision",**call_fence)
            if pe or not pr: failures.append({"supplier_id":sid,"stage":"policy","error":pe}); continue
            candidates.append({"supplier_id":sid,"quote":q,"transport":tr.get("payload",{}),"policy":pr.get("payload",{})})

        rank={"ACCEPT":0,"HUMAN_APPROVAL":1}
        eligible=[c for c in candidates if c["policy"].get("decision") in rank]
        eligible.sort(key=lambda c:(rank[c["policy"]["decision"]],c["policy"].get("calculated",{}).get("total_cost",10**18),c["policy"].get("calculated",{}).get("eta_hours",10**9),c["supplier_id"]))
        result={"trace_id":trace,"constraints":constraints,"candidates":candidates,"failures":failures,"selected_plan":eligible[0] if eligible else None}
        try:
            if not eligible:
                result["outcome"]="NO_FEASIBLE_PLAN"
                self.store.set_state(tid,TaskState.COMPLETED,result=result,event_type="task.completed.no_feasible_plan",expected_states={TaskState.WORKING},**fence)
            elif eligible[0]["policy"]["decision"]=="HUMAN_APPROVAL":
                result["outcome"]="HUMAN_APPROVAL"
                self.store.set_state(tid,TaskState.INPUT_REQUIRED,result=result,event_type="task.input_required",detail={"reason":"HUMAN_APPROVAL","selected_plan":eligible[0]},expected_states={TaskState.WORKING},**fence)
            else:
                result["outcome"]="ACCEPT"
                self.store.set_state(tid,TaskState.COMPLETED,result=result,event_type="task.completed.accepted",expected_states={TaskState.WORKING},**fence)
        except StateConflict:
            # Another actor may have legally canceled/transitioned the task. Never overwrite it.
            self.store.event(tid,"workflow.state_conflict",{"attempted_outcome":result.get("outcome")})

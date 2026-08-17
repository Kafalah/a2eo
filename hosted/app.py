# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import uuid

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse

from .auth import require_admin, require_auth, validate_agent_endpoint
from .config import get_settings
from .models import AgentRegistration, HumanDecision, ProcurementTaskRequest, TaskState
from .store import IdempotencyConflict, StateConflict, Store
from .views import public_task

settings=get_settings(); store=Store(settings.db_path)


def seed() -> None:
    seeds = [
        {"agent_id":"supplier-a","role":"supplier","endpoint":settings.supplier_a_url,"metadata":{"demo":True,"approved_supplier":True}},
        {"agent_id":"supplier-b","role":"supplier","endpoint":settings.supplier_b_url,"metadata":{"demo":True,"approved_supplier":True}},
        {"agent_id":"logistics-agent","role":"logistics","endpoint":settings.logistics_url,"metadata":{"demo":True}},
        {"agent_id":"policy-service","role":"policy","endpoint":settings.policy_url,"metadata":{"deterministic":True}},
    ]
    for a in seeds:
        validate_agent_endpoint(a["endpoint"])
    store.seed_agents(seeds)


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed(); yield

app=FastAPI(
    title="A2EO Core Reliability & Binding Alpha / A2EO 核心可靠性与绑定 Alpha",
    version="0.4.3a0",
    description="Reliability-hardened experimental control plane with A2A and MCP bindings. Not production software / 加入可靠性与 A2A、MCP 绑定的实验控制面，非生产软件。",
    lifespan=lifespan,
    openapi_tags=[
        {"name":"system","description":"Health and service metadata / 健康检查与服务信息"},
        {"name":"tasks","description":"Asynchronous procurement tasks / 异步采购任务"},
        {"name":"agents","description":"Admin-only Agent registry / 仅管理员可写 Agent 注册表"},
        {"name":"a2a","description":"Experimental A2A v1.0 HTTP+JSON binding / 实验性 A2A v1.0 HTTP+JSON 绑定"},
        {"name":"mcp","description":"Experimental MCP 2026-07-28 tool binding / 实验性 MCP 2026-07-28 工具绑定"},
    ],
)

@app.exception_handler(KeyError)
async def not_found(_, exc: KeyError):
    return JSONResponse(status_code=404,content={"error":{"code":"NOT_FOUND","message":str(exc)}})

@app.exception_handler(IdempotencyConflict)
async def idem_conflict(_, exc: IdempotencyConflict):
    return JSONResponse(status_code=409, content={"error":{"code":"IDEMPOTENCY_CONFLICT","message":str(exc)}})

@app.exception_handler(StateConflict)
async def state_conflict(_, exc: StateConflict):
    return JSONResponse(status_code=409, content={"error":{"code":"STATE_CONFLICT","current":exc.current,"target":exc.target,"expected":list(exc.expected)}})

@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id=request.headers.get("X-Request-Id") or f"req-{uuid.uuid4().hex[:12]}"
    response=await call_next(request)
    response.headers["X-Request-Id"]=request_id
    response.headers["X-A2EO-Version"]="0.4.3a0"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Cache-Control"]="no-store"
    return response

@app.get("/healthz",tags=["system"])
def health(): return {"status":"ok","version":"0.4.3a0"}

@app.get("/readyz",tags=["system"])
def ready():
    try: store.list_agents(); return {"status":"ready"}
    except Exception as exc: return JSONResponse(status_code=503,content={"status":"not_ready","error":type(exc).__name__})

@app.get("/v1/info",tags=["system"])
def info(tenant: str = Depends(require_auth)):
    insecure = settings.api_key == "dev-secret-change-me" or settings.admin_api_key == "dev-admin-change-me"
    return {"service":"a2eo-core-reliability-binding-alpha","version":"0.4.3a0","profile_version":"0.2.0-alpha","tenant_id":tenant,
            "security_warning":"default development credentials are active" if insecure else None,
            "warning":"Experimental only / 仅用于实验，不执行真实采购或付款"}


def ensure_audit_chain(task_id: str, tenant: str) -> None:
    if not store.verify_event_chain(task_id, tenant):
        raise HTTPException(status_code=409, detail={"code":"AUDIT_CHAIN_INVALID","message":"Task audit chain integrity check failed / 任务审计链完整性校验失败"})


def ensure_approval_context_fresh(task: dict) -> None:
    try:
        expiry = task["result"]["selected_plan"]["quote"]["quote_valid_until"]
        dt = datetime.fromisoformat(str(expiry).replace("Z", "+00:00"))
        now_utc = datetime.now(timezone.utc)
        if dt.tzinfo is None or dt.astimezone(timezone.utc) <= now_utc:
            raise ValueError("expired")
        deadline = datetime.fromisoformat(str(task["result"]["constraints"]["required_delivery_at"]).replace("Z", "+00:00")).astimezone(timezone.utc)
        eta_hours = float(task["result"]["selected_plan"]["policy"]["calculated"]["eta_hours"] or 1e18)
        if now_utc + timedelta(hours=eta_hours) > deadline:
            raise ValueError("deadline stale")
    except Exception:
        raise HTTPException(status_code=409, detail={"code":"APPROVAL_CONTEXT_STALE","message":"Selected quote is expired or cannot be revalidated; create a new task / 所选报价已过期或无法重新验证，请重新创建任务"})

@app.post("/v1/tasks/procurement",tags=["tasks"],status_code=status.HTTP_202_ACCEPTED)
def create_task(body: ProcurementTaskRequest, tenant: str = Depends(require_auth),
                idempotency_key: str | None = Header(default=None,alias="Idempotency-Key")):
    if idempotency_key is not None and not (8 <= len(idempotency_key) <= 200):
        raise HTTPException(status_code=400,detail={"code":"INVALID_IDEMPOTENCY_KEY","message":"8-200 characters required / 需要 8-200 个字符"})
    task,replay=store.create_task(tenant,body.model_dump(),idempotency_key)
    task["idempotent_replay"]=replay
    return public_task(task)

@app.get("/v1/tasks",tags=["tasks"])
def list_tasks(limit: int = Query(default=50,ge=1,le=100), tenant: str = Depends(require_auth)):
    return {"items":[public_task(t) for t in store.list_tasks(tenant,limit)]}

@app.get("/v1/tasks/{task_id}",tags=["tasks"])
def get_task(task_id: str, tenant: str = Depends(require_auth)):
    return public_task(store.get_task(task_id,tenant))

@app.get("/v1/tasks/{task_id}/events",tags=["tasks"])
def task_events(task_id: str, tenant: str = Depends(require_auth)):
    return {"items":store.events(task_id,tenant), "chain_valid": store.verify_event_chain(task_id,tenant)}

@app.post("/v1/tasks/{task_id}/cancel",tags=["tasks"])
def cancel(task_id: str, body: HumanDecision, tenant: str = Depends(require_auth)):
    task=store.get_task(task_id,tenant)
    ensure_audit_chain(task_id, tenant)
    allowed={TaskState.SUBMITTED.value,TaskState.INPUT_REQUIRED.value}
    if task["state"] not in allowed:
        raise HTTPException(status_code=409,detail={"code":"TASK_NOT_CANCELABLE","state":task["state"]})
    result=dict(task["result"] or {});result["outcome"]="CANCELED";result["cancel"]={"note":body.note}
    expected={TaskState.SUBMITTED} if task["state"]==TaskState.SUBMITTED.value else {TaskState.INPUT_REQUIRED}
    store.set_state(task_id,TaskState.CANCELED,result=result,event_type="task.canceled",detail=result["cancel"],expected_states=expected)
    return public_task(store.get_task(task_id,tenant))

@app.post("/v1/tasks/{task_id}/approve",tags=["tasks"])
def approve(task_id: str, body: HumanDecision, tenant: str = Depends(require_auth)):
    task=store.get_task(task_id,tenant)
    ensure_audit_chain(task_id, tenant)
    if task["state"] != TaskState.INPUT_REQUIRED.value:
        raise HTTPException(status_code=409,detail={"code":"TASK_NOT_INPUT_REQUIRED","state":task["state"]})
    ensure_approval_context_fresh(task)
    result=dict(task["result"] or {}); result["outcome"]="ACCEPT"; result["human_approval"]={"decision":"APPROVED","note":body.note}
    store.set_state(task_id,TaskState.COMPLETED,result=result,event_type="human.approved",detail=result["human_approval"],expected_states={TaskState.INPUT_REQUIRED})
    return public_task(store.get_task(task_id,tenant))

@app.post("/v1/tasks/{task_id}/reject",tags=["tasks"])
def reject(task_id: str, body: HumanDecision, tenant: str = Depends(require_auth)):
    task=store.get_task(task_id,tenant)
    ensure_audit_chain(task_id, tenant)
    if task["state"] != TaskState.INPUT_REQUIRED.value:
        raise HTTPException(status_code=409,detail={"code":"TASK_NOT_INPUT_REQUIRED","state":task["state"]})
    result=dict(task["result"] or {}); result["outcome"]="REJECTED_BY_HUMAN"; result["human_approval"]={"decision":"REJECTED","note":body.note}
    store.set_state(task_id,TaskState.REJECTED,result=result,event_type="human.rejected",detail=result["human_approval"],expected_states={TaskState.INPUT_REQUIRED})
    return public_task(store.get_task(task_id,tenant))

@app.get("/v1/tasks/{task_id}/effects",tags=["tasks"])
def task_effects(task_id: str, tenant: str = Depends(require_auth)):
    store.get_task(task_id,tenant)
    return {"items":store.list_effects(task_id)}


@app.get("/v1/agents",tags=["agents"])
def agents(role: str | None = Query(default=None), admin: str = Depends(require_admin)):
    return {"items":store.list_agents(role)}

@app.post("/v1/agents",tags=["agents"])
def register_agent(body: AgentRegistration, admin: str = Depends(require_admin)):
    data=body.model_dump(); data["endpoint"] = validate_agent_endpoint(data["endpoint"])
    return store.upsert_agent(data)


# Protocol bindings are mounted after the canonical Core API so they reuse the same Store/security boundary.
from bindings.a2a.adapter import create_router as create_a2a_router
from bindings.mcp.adapter import create_router as create_mcp_router
app.include_router(create_a2a_router(store, require_auth))
app.include_router(create_mcp_router(store, require_auth))

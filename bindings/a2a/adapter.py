# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request

from hosted.models import TaskState
from hosted.store import StateConflict, Store

EXTENSION_URI = 'urn:a2eo:profile:industrial-logistics:v0.2'
SKILL_ID = 'industrial_spare_parts_procurement'
TERMINAL_OR_INTERRUPTED = {
    TaskState.COMPLETED.value, TaskState.FAILED.value, TaskState.CANCELED.value,
    TaskState.REJECTED.value, TaskState.INPUT_REQUIRED.value,
}


def _message(message: str, *, task_id: str | None = None, context_id: str | None = None, data: dict[str, Any] | None = None) -> dict[str, Any]:
    parts: list[dict[str, Any]] = [{'text': message, 'mediaType': 'text/plain'}]
    if data is not None:
        parts.append({'data': data, 'mediaType': 'application/json'})
    out: dict[str, Any] = {'messageId': f'msg-{uuid.uuid4().hex[:16]}', 'role': 'ROLE_AGENT', 'parts': parts,
                           'extensions': [EXTENSION_URI]}
    if task_id: out['taskId'] = task_id
    if context_id: out['contextId'] = context_id
    return out


def to_a2a_task(task: dict[str, Any]) -> dict[str, Any]:
    status: dict[str, Any] = {'state': task['state'], 'timestamp': task['updated_at']}
    if task['state'] == TaskState.INPUT_REQUIRED.value:
        status['message'] = _message('Human approval required / 需要人工审批', task_id=task['task_id'],
                                     context_id=task['trace_id'], data={'outcome':'HUMAN_APPROVAL'})
    elif task.get('error'):
        status['message'] = _message('Task failed / 任务失败', task_id=task['task_id'], context_id=task['trace_id'], data=task['error'])
    artifacts=[]
    if task.get('result') is not None:
        artifacts.append({
            'artifactId': 'procurement-result',
            'name': 'A2EO Procurement Result / 采购结果',
            'description': 'Structured result produced by the A2EO core profile.',
            'parts': [{'data': task['result'], 'mediaType':'application/json'}],
            'extensions': [EXTENSION_URI],
        })
    return {
        'id': task['task_id'],
        'contextId': task['trace_id'],
        'status': status,
        'artifacts': artifacts,
        'metadata': {
            'a2eoProfileVersion': '0.2.0-alpha',
            'attemptCount': task.get('attempt_count', 0),
        },
    }


def _extract_data_part(message: dict[str, Any]) -> dict[str, Any]:
    parts=message.get('parts')
    if not isinstance(parts,list) or not parts:
        raise HTTPException(status_code=400, detail={'code':'A2A_INVALID_MESSAGE','message':'message.parts required'})
    for part in parts:
        if isinstance(part,dict) and isinstance(part.get('data'),dict):
            return part['data']
    raise HTTPException(status_code=400, detail={'code':'A2A_STRUCTURED_DATA_REQUIRED','message':'A2EO binding requires a structured data Part'})


def _validate_tenant(body: dict[str, Any], authenticated_tenant: str) -> None:
    tenant=body.get('tenant')
    if tenant and tenant != authenticated_tenant:
        raise HTTPException(status_code=403, detail={'code':'A2A_TENANT_MISMATCH'})


def _approval_fresh(task: dict[str, Any]) -> bool:
    try:
        expiry=datetime.fromisoformat(str(task['result']['selected_plan']['quote']['quote_valid_until']).replace('Z','+00:00')).astimezone(timezone.utc)
        deadline=datetime.fromisoformat(str(task['result']['constraints']['required_delivery_at']).replace('Z','+00:00')).astimezone(timezone.utc)
        eta=float(task['result']['selected_plan']['policy']['calculated']['eta_hours'])
        n=datetime.now(timezone.utc)
        return expiry>n and n+timedelta(hours=eta)<=deadline
    except Exception:
        return False


def create_router(store: Store, require_auth: Callable[..., str]) -> APIRouter:
    router=APIRouter()

    @router.get('/.well-known/agent-card.json', tags=['a2a'])
    def agent_card(request: Request):
        base=str(request.base_url).rstrip('/')
        return {
            'name':'A2EO Industrial Procurement Coordinator',
            'description':'Experimental A2A v1.0 binding for industrial spare-parts procurement and logistics coordination / 工业备件采购与物流协同实验性 A2A 绑定',
            'supportedInterfaces':[{'url':f'{base}/a2a/v1','protocolBinding':'HTTP+JSON','protocolVersion':'1.0'}],
            'provider':{'url':base,'organization':'A2EO Open-Source Project'},
            'version':'0.4.3a0',
            'capabilities':{
                'streaming':False,
                'pushNotifications':False,
                'extendedAgentCard':False,
                'extensions':[{'uri':EXTENSION_URI,'description':'A2EO Industrial & Logistics domain profile; A2EO does not replace A2A, AIP or MCP','required':False,
                               'params':{'profileVersion':'0.2.0-alpha'}}],
            },
            'securitySchemes':{
                'tenantApiKey':{'apiKeySecurityScheme':{'description':'Preview tenant credential','location':'header','name':'X-API-Key'}}
            },
            'securityRequirements':[{'schemes':{'tenantApiKey':{'list':[]}}}],
            'defaultInputModes':['application/json'],
            'defaultOutputModes':['application/json'],
            'skills':[{
                'id':SKILL_ID,
                'name':'Industrial Spare-Parts Procurement / 工业备件采购',
                'description':'Coordinate qualified suppliers, transport feasibility, deterministic policy and human approval.',
                'tags':['industrial','procurement','logistics','a2eo'],
                'examples':['Find a feasible plan for two 6205-2RS bearings within 8 hours.'],
                'inputModes':['application/json'],
                'outputModes':['application/json'],
            }],
        }

    @router.post('/a2a/v1/message:send', tags=['a2a'])
    async def send_message(body: dict[str, Any] = Body(...), tenant: str = Depends(require_auth)):
        _validate_tenant(body, tenant)
        msg=body.get('message')
        if not isinstance(msg,dict) or not msg.get('messageId'):
            raise HTTPException(status_code=400, detail={'code':'A2A_INVALID_MESSAGE','message':'message.messageId required'})
        data=_extract_data_part(msg)
        skill=data.get('skill')
        task_id=msg.get('taskId')
        if skill == 'human_decision':
            if not task_id:
                raise HTTPException(status_code=400, detail={'code':'A2A_TASK_ID_REQUIRED'})
            task=store.get_task(task_id,tenant)
            if task['state'] != TaskState.INPUT_REQUIRED.value:
                raise HTTPException(status_code=409, detail={'code':'A2A_TASK_NOT_INPUT_REQUIRED','state':task['state']})
            if not store.verify_event_chain(task_id,tenant):
                raise HTTPException(status_code=409, detail={'code':'AUDIT_CHAIN_INVALID'})
            decision=str((data.get('input') or {}).get('decision','')).upper()
            note=(data.get('input') or {}).get('note')
            result=dict(task.get('result') or {})
            if decision == 'APPROVE':
                if not _approval_fresh(task):
                    raise HTTPException(status_code=409, detail={'code':'APPROVAL_CONTEXT_STALE'})
                result['outcome']='ACCEPT'; result['human_approval']={'decision':'APPROVED','note':note,'via':'A2A'}
                store.set_state(task_id,TaskState.COMPLETED,result=result,event_type='a2a.human.approved',
                                detail=result['human_approval'],expected_states={TaskState.INPUT_REQUIRED})
            elif decision == 'REJECT':
                result['outcome']='REJECTED_BY_HUMAN'; result['human_approval']={'decision':'REJECTED','note':note,'via':'A2A'}
                store.set_state(task_id,TaskState.REJECTED,result=result,event_type='a2a.human.rejected',
                                detail=result['human_approval'],expected_states={TaskState.INPUT_REQUIRED})
            else:
                raise HTTPException(status_code=400, detail={'code':'A2A_INVALID_DECISION'})
            return {'task':to_a2a_task(store.get_task(task_id,tenant))}

        if skill != SKILL_ID:
            raise HTTPException(status_code=400, detail={'code':'A2A_UNSUPPORTED_SKILL','supported':[SKILL_ID,'human_decision']})
        payload=data.get('input')
        if not isinstance(payload,dict):
            raise HTTPException(status_code=400, detail={'code':'A2A_INPUT_REQUIRED'})
        # Reuse the canonical Pydantic domain validation without adding a second schema dialect.
        from hosted.models import ProcurementTaskRequest
        try:
            request=ProcurementTaskRequest.model_validate(payload).model_dump()
        except Exception as exc:
            raise HTTPException(status_code=422, detail={'code':'A2A_INVALID_PROCUREMENT_INPUT','message':str(exc)}) from exc
        metadata=body.get('metadata') if isinstance(body.get('metadata'),dict) else {}
        idem=metadata.get('idempotencyKey') or f"a2a:{msg['messageId']}"
        task,_=store.create_task(tenant,request,str(idem))
        config=body.get('configuration') if isinstance(body.get('configuration'),dict) else {}
        if not bool(config.get('returnImmediately',False)):
            # A2A v1.0 says the non-immediate form waits for a terminal/interrupted state.
            for _ in range(300):
                task=store.get_task(task['task_id'],tenant)
                if task['state'] in TERMINAL_OR_INTERRUPTED:
                    break
                await asyncio.sleep(0.1)
        return {'task':to_a2a_task(store.get_task(task['task_id'],tenant))}

    @router.get('/a2a/v1/tasks/{task_id}', tags=['a2a'])
    def get_task(task_id: str, tenant_param: str | None = Query(default=None,alias='tenant'), tenant: str = Depends(require_auth)):
        if tenant_param and tenant_param != tenant:
            raise HTTPException(status_code=403,detail={'code':'A2A_TENANT_MISMATCH'})
        return to_a2a_task(store.get_task(task_id,tenant))

    @router.get('/a2a/v1/tasks', tags=['a2a'])
    def list_tasks(page_size: int = Query(default=50,alias='pageSize',ge=1,le=100), tenant: str = Depends(require_auth)):
        items=[to_a2a_task(t) for t in store.list_tasks(tenant,page_size)]
        return {'tasks':items,'nextPageToken':'','pageSize':len(items),'totalSize':len(items)}

    @router.post('/a2a/v1/tasks/{task_id}:cancel', tags=['a2a'])
    def cancel_task(task_id: str, body: dict[str,Any] = Body(default_factory=dict), tenant: str = Depends(require_auth)):
        _validate_tenant(body,tenant)
        task=store.get_task(task_id,tenant)
        if not store.verify_event_chain(task_id,tenant):
            raise HTTPException(status_code=409,detail={'code':'AUDIT_CHAIN_INVALID'})
        if task['state'] not in {TaskState.SUBMITTED.value,TaskState.INPUT_REQUIRED.value}:
            raise HTTPException(status_code=409,detail={'code':'TASK_NOT_CANCELABLE','state':task['state']})
        expected={TaskState.SUBMITTED} if task['state']==TaskState.SUBMITTED.value else {TaskState.INPUT_REQUIRED}
        result=dict(task.get('result') or {}); result['outcome']='CANCELED'; result['cancel']={'via':'A2A','metadata':body.get('metadata',{})}
        store.set_state(task_id,TaskState.CANCELED,result=result,event_type='a2a.task.canceled',detail=result['cancel'],expected_states=expected)
        return to_a2a_task(store.get_task(task_id,tenant))

    return router

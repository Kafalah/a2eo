# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from bindings.a2a.adapter import EXTENSION_URI, SKILL_ID, create_router
from hosted.models import TaskState
from hosted.store import Store


class A2ABindingTests(unittest.TestCase):
    def setUp(self):
        self.td=tempfile.TemporaryDirectory(prefix='a2eo-a2a-')
        self.store=Store(self.td.name+'/a2a.db')
        def auth(x_api_key: str | None = Header(default=None,alias='X-API-Key'),
                 x_tenant_id: str | None = Header(default=None,alias='X-Tenant-Id')) -> str:
            if x_api_key!='tenant-a-secret' or x_tenant_id!='tenant-a':
                raise HTTPException(status_code=401)
            return 'tenant-a'
        app=FastAPI(); app.include_router(create_router(self.store,auth)); self.client=TestClient(app)
        self.headers={'X-API-Key':'tenant-a-secret','X-Tenant-Id':'tenant-a'}

    def tearDown(self): self.td.cleanup()

    def message_body(self,message_id='m-001',**overrides):
        inp={'part_number':'6205-2RS','quantity':2,'deadline_hours':8,'max_total_cost':2000,'destination_id':'plant-a'}
        inp.update(overrides)
        return {'tenant':'tenant-a','message':{'messageId':message_id,'role':'ROLE_USER','parts':[{'data':{'skill':SKILL_ID,'input':inp},'mediaType':'application/json'}], 'extensions':[EXTENSION_URI]},
                'configuration':{'returnImmediately':True}}

    def test_agent_card_declares_v1_http_json_skill_and_extension(self):
        r=self.client.get('/.well-known/agent-card.json'); self.assertEqual(r.status_code,200); card=r.json()
        self.assertEqual(card['supportedInterfaces'][0]['protocolVersion'],'1.0')
        self.assertEqual(card['supportedInterfaces'][0]['protocolBinding'],'HTTP+JSON')
        self.assertEqual(card['skills'][0]['id'],SKILL_ID)
        self.assertEqual(card['capabilities']['extensions'][0]['uri'],EXTENSION_URI)

    def test_send_message_creates_core_task_and_maps_submitted_state(self):
        r=self.client.post('/a2a/v1/message:send',headers=self.headers,json=self.message_body()); self.assertEqual(r.status_code,200)
        task=r.json()['task']; self.assertEqual(task['status']['state'],TaskState.SUBMITTED.value)
        self.assertNotIn('leaseToken', task.get('metadata',{}))
        core=self.store.get_task(task['id'],'tenant-a'); self.assertEqual(core['trace_id'],task['contextId'])

    def test_message_id_is_default_idempotency_boundary(self):
        body=self.message_body('m-same')
        a=self.client.post('/a2a/v1/message:send',headers=self.headers,json=body).json()['task']
        b=self.client.post('/a2a/v1/message:send',headers=self.headers,json=body).json()['task']
        self.assertEqual(a['id'],b['id'])

    def test_tenant_mismatch_is_rejected(self):
        body=self.message_body(); body['tenant']='tenant-b'
        r=self.client.post('/a2a/v1/message:send',headers=self.headers,json=body); self.assertEqual(r.status_code,403)

    def test_get_task_maps_result_to_artifact(self):
        created=self.client.post('/a2a/v1/message:send',headers=self.headers,json=self.message_body('m-result')).json()['task']
        claim=self.store.claim_next('worker-a',lease_seconds=30,max_attempts=3)
        self.store.set_state(created['id'],TaskState.COMPLETED,result={'outcome':'ACCEPT','selected_plan':{'supplier_id':'supplier-a'}},
                             expected_states={TaskState.WORKING},worker_id='worker-a',lease_token=claim['lease_token'])
        r=self.client.get(f"/a2a/v1/tasks/{created['id']}",headers=self.headers); self.assertEqual(r.status_code,200)
        t=r.json(); self.assertEqual(t['status']['state'],TaskState.COMPLETED.value)
        self.assertEqual(t['artifacts'][0]['parts'][0]['data']['outcome'],'ACCEPT')

    def test_cancel_submitted_task(self):
        created=self.client.post('/a2a/v1/message:send',headers=self.headers,json=self.message_body('m-cancel')).json()['task']
        r=self.client.post(f"/a2a/v1/tasks/{created['id']}:cancel",headers=self.headers,json={'tenant':'tenant-a','metadata':{'reason':'test'}})
        self.assertEqual(r.status_code,200); self.assertEqual(r.json()['status']['state'],TaskState.CANCELED.value)

    def test_structured_human_approval_continuation(self):
        created=self.client.post('/a2a/v1/message:send',headers=self.headers,json=self.message_body('m-human')).json()['task']
        claim=self.store.claim_next('worker-a',lease_seconds=30,max_attempts=3)
        future=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat().replace('+00:00','Z')
        deadline=(datetime.now(timezone.utc)+timedelta(hours=10)).isoformat().replace('+00:00','Z')
        result={'outcome':'HUMAN_APPROVAL','constraints':{'required_delivery_at':deadline},
                'selected_plan':{'quote':{'quote_valid_until':future},'policy':{'calculated':{'eta_hours':1}}}}
        self.store.set_state(created['id'],TaskState.INPUT_REQUIRED,result=result,expected_states={TaskState.WORKING},
                             worker_id='worker-a',lease_token=claim['lease_token'])
        body={'tenant':'tenant-a','message':{'messageId':'m-approve','taskId':created['id'],'role':'ROLE_USER',
              'parts':[{'data':{'skill':'human_decision','input':{'decision':'APPROVE','note':'ok'}},'mediaType':'application/json'}]}}
        r=self.client.post('/a2a/v1/message:send',headers=self.headers,json=body); self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()['task']['status']['state'],TaskState.COMPLETED.value)


if __name__=='__main__': unittest.main(verbosity=2)

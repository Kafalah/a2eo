# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone

from hosted.models import TaskState
from hosted.protocol import EnvelopeValidationError, envelope, validate_response_envelope
from hosted.store import IdempotencyConflict, StateConflict, Store


class SecurityHardeningTests(unittest.TestCase):
    def setUp(self):
        self.td=tempfile.TemporaryDirectory(prefix="a2eo-sec-")
        self.store=Store(self.td.name+"/sec.db")

    def tearDown(self):
        self.td.cleanup()

    def _task(self):
        req={"part_number":"6205-2RS","quantity":2,"deadline_hours":8,"max_total_cost":2000,"auto_approval_limit":5000,"destination_id":"plant-a","metadata":{}}
        return self.store.create_task("tenant-a",req,"idem-security-001")[0],req

    def test_idempotency_conflict_detected(self):
        task,req=self._task()
        changed=dict(req);changed["quantity"]=3
        with self.assertRaises(IdempotencyConflict):
            self.store.create_task("tenant-a",changed,"idem-security-001")

    def test_terminal_state_cannot_be_overwritten(self):
        task,_=self._task();tid=task["task_id"]
        claimed=self.store.claim_next("worker-1");self.assertEqual(claimed["state"],TaskState.WORKING.value)
        self.store.set_state(tid,TaskState.COMPLETED,result={"outcome":"ACCEPT"},expected_states={TaskState.WORKING})
        with self.assertRaises(StateConflict):
            self.store.set_state(tid,TaskState.FAILED,error={"code":"LATE_FAILURE"},expected_states={TaskState.WORKING})
        self.assertEqual(self.store.get_task(tid)["state"],TaskState.COMPLETED.value)

    def test_cancel_submitted_wins_and_worker_cannot_claim_it(self):
        task,_=self._task();tid=task["task_id"]
        self.store.set_state(tid,TaskState.CANCELED,result={"outcome":"CANCELED"},expected_states={TaskState.SUBMITTED})
        self.assertIsNone(self.store.claim_next("worker-1"))

    def test_remote_message_replay_detected(self):
        task,_=self._task();tid=task["task_id"]
        self.assertTrue(self.store.record_remote_message(tid,"msg-123","supplier-a"))
        self.assertFalse(self.store.record_remote_message(tid,"msg-123","supplier-a"))

    def test_hosted_audit_hash_chain_detects_db_tamper(self):
        task,_=self._task();tid=task["task_id"]
        self.store.event(tid,"security.test",{"x":1})
        self.assertTrue(self.store.verify_event_chain(tid))
        with self.store.conn() as c:
            c.execute("UPDATE events SET detail_json=? WHERE task_id=? AND event_type=?", ('{"x":999}',tid,"security.test"))
        self.assertFalse(self.store.verify_event_chain(tid))

    def test_response_envelope_rejects_trace_and_sender_mismatch(self):
        req=envelope(trace_id="trace-1",correlation_id="corr-1",idem="idem-1",kind="command",msg_type="rfq.request",sender="factory",receiver="supplier-a",payload={})
        resp=envelope(trace_id="trace-1",correlation_id="corr-1",idem="idem-1",kind="response",msg_type="rfq.quote",sender="supplier-a",receiver="factory",payload={})
        validate_response_envelope(resp,request=req,expected_sender="supplier-a",expected_type="rfq.quote",max_age_seconds=300)
        forged=dict(resp);forged["trace_id"]="trace-other"
        with self.assertRaises(EnvelopeValidationError):
            validate_response_envelope(forged,request=req,expected_sender="supplier-a",expected_type="rfq.quote",max_age_seconds=300)
        forged=dict(resp);forged["sender"]={"agent_id":"supplier-evil"}
        with self.assertRaises(EnvelopeValidationError):
            validate_response_envelope(forged,request=req,expected_sender="supplier-a",expected_type="rfq.quote",max_age_seconds=300)


if __name__=="__main__":
    unittest.main(verbosity=2)

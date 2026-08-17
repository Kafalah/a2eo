# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from hosted.models import TaskState
from hosted.store import EffectConflict, LeaseLost, Store


def past_iso(seconds: int = 1) -> str:
    return (datetime.now(timezone.utc)-timedelta(seconds=seconds)).isoformat().replace('+00:00','Z')


class WorkerLeaseReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.td=tempfile.TemporaryDirectory(prefix='a2eo-rel-')
        self.store=Store(self.td.name+'/rel.db')

    def tearDown(self): self.td.cleanup()

    def task(self, idem='idem-rel-001'):
        req={'part_number':'6205-2RS','quantity':2,'deadline_hours':8,'max_total_cost':2000,'currency':'CNY','destination_id':'plant-a','metadata':{}}
        return self.store.create_task('tenant-a',req,idem)[0]

    def expire(self, task_id: str):
        with self.store.conn() as c:
            c.execute('UPDATE tasks SET lease_expires_at=? WHERE task_id=?',(past_iso(),task_id))

    def test_claim_issues_lease_and_fencing_token(self):
        self.task()
        t=self.store.claim_next('worker-a',lease_seconds=30,max_attempts=3)
        self.assertEqual(t['state'],TaskState.WORKING.value)
        self.assertEqual(t['worker_id'],'worker-a')
        self.assertEqual(t['lease_token'],1)
        self.assertEqual(t['attempt_count'],1)
        self.assertTrue(t['lease_expires_at'])

    def test_expired_lease_is_reclaimed_and_stale_worker_is_fenced(self):
        t=self.task(); first=self.store.claim_next('worker-a',lease_seconds=30,max_attempts=3)
        self.expire(t['task_id'])
        second=self.store.claim_next('worker-b',lease_seconds=30,max_attempts=3)
        self.assertEqual(second['worker_id'],'worker-b')
        self.assertEqual(second['lease_token'],2)
        self.assertEqual(second['attempt_count'],2)
        with self.assertRaises(LeaseLost):
            self.store.set_state(t['task_id'],TaskState.COMPLETED,result={'outcome':'STALE'},
                                 expected_states={TaskState.WORKING},worker_id='worker-a',lease_token=first['lease_token'])
        self.store.set_state(t['task_id'],TaskState.COMPLETED,result={'outcome':'NEW_OWNER'},
                             expected_states={TaskState.WORKING},worker_id='worker-b',lease_token=second['lease_token'])
        self.assertEqual(self.store.get_task(t['task_id'])['result']['outcome'],'NEW_OWNER')

    def test_heartbeat_extends_live_lease_but_not_expired_lease(self):
        t=self.task(); claim=self.store.claim_next('worker-a',lease_seconds=30,max_attempts=3)
        before=claim['lease_expires_at']
        self.assertTrue(self.store.heartbeat(t['task_id'],'worker-a',claim['lease_token'],lease_seconds=60))
        after=self.store.get_task(t['task_id'])['lease_expires_at']
        self.assertGreater(after,before)
        self.expire(t['task_id'])
        self.assertFalse(self.store.heartbeat(t['task_id'],'worker-a',claim['lease_token'],lease_seconds=60))
        with self.assertRaises(LeaseLost):
            self.store.assert_lease(t['task_id'],'worker-a',claim['lease_token'])

    def test_attempt_exhaustion_fails_closed(self):
        t=self.task(); one=self.store.claim_next('worker-a',lease_seconds=30,max_attempts=2)
        self.expire(t['task_id']); two=self.store.claim_next('worker-b',lease_seconds=30,max_attempts=2)
        self.assertEqual(two['attempt_count'],2)
        self.expire(t['task_id'])
        self.assertIsNone(self.store.claim_next('worker-c',lease_seconds=30,max_attempts=2))
        done=self.store.get_task(t['task_id'])
        self.assertEqual(done['state'],TaskState.FAILED.value)
        self.assertEqual(done['error']['code'],'WORKER_ATTEMPTS_EXHAUSTED')
        self.assertIn('task.dead_lettered',{e['type'] for e in self.store.events(t['task_id'])})


class SideEffectLedgerTests(unittest.TestCase):
    def setUp(self):
        self.td=tempfile.TemporaryDirectory(prefix='a2eo-effects-')
        self.store=Store(self.td.name+'/effects.db')
        req={'part_number':'6205-2RS','quantity':2,'deadline_hours':8,'max_total_cost':2000,'currency':'CNY','destination_id':'plant-a','metadata':{}}
        self.task=self.store.create_task('tenant-a',req,'idem-effects-001')[0]

    def tearDown(self): self.td.cleanup()

    def test_effect_reservation_is_idempotent(self):
        request={'supplier_id':'supplier-a','quantity':2}
        a,replay1=self.store.reserve_effect(self.task['task_id'],'po:create:001','purchase_order.create',request)
        b,replay2=self.store.reserve_effect(self.task['task_id'],'po:create:001','purchase_order.create',request)
        self.assertFalse(replay1); self.assertTrue(replay2); self.assertEqual(a['effect_id'],b['effect_id'])

    def test_effect_key_body_conflict_is_rejected(self):
        self.store.reserve_effect(self.task['task_id'],'po:create:001','purchase_order.create',{'quantity':2})
        with self.assertRaises(EffectConflict):
            self.store.reserve_effect(self.task['task_id'],'po:create:001','purchase_order.create',{'quantity':3})

    def test_completed_effect_is_stable_and_compensatable(self):
        self.store.reserve_effect(self.task['task_id'],'booking:001','transport.booking.create',{'route':'A'})
        done=self.store.complete_effect(self.task['task_id'],'booking:001',external_ref='BOOK-9',result={'status':'CONFIRMED'})
        self.assertEqual(done['status'],'COMPLETED')
        replay=self.store.complete_effect(self.task['task_id'],'booking:001',external_ref='BOOK-9',result={'status':'CONFIRMED'})
        self.assertEqual(replay['external_ref'],'BOOK-9')
        comp=self.store.compensate_effect(self.task['task_id'],'booking:001',{'action':'cancel_booking','external_ref':'BOOK-9'})
        self.assertEqual(comp['status'],'COMPENSATED')

    def test_only_completed_effect_can_be_compensated(self):
        self.store.reserve_effect(self.task['task_id'],'po:create:002','purchase_order.create',{'quantity':2})
        with self.assertRaises(EffectConflict):
            self.store.compensate_effect(self.task['task_id'],'po:create:002',{'action':'cancel'})

    def test_effect_events_are_in_audit_chain(self):
        self.store.reserve_effect(self.task['task_id'],'po:create:003','purchase_order.create',{'quantity':2})
        self.store.complete_effect(self.task['task_id'],'po:create:003',external_ref='PO-3',result={'ok':True})
        self.store.compensate_effect(self.task['task_id'],'po:create:003',{'action':'cancel_po'})
        self.assertTrue(self.store.verify_event_chain(self.task['task_id']))
        kinds={e['type'] for e in self.store.events(self.task['task_id'])}
        self.assertTrue({'effect.reserved','effect.completed','effect.compensated'} <= kinds)


if __name__=='__main__': unittest.main(verbosity=2)

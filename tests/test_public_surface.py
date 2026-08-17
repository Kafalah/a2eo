# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import unittest

from bindings.a2a.adapter import to_a2a_task
from hosted.views import public_task


class PublicSurfaceTests(unittest.TestCase):
    def task(self):
        return {
            "task_id":"task-1","tenant_id":"tenant-a","trace_id":"trace-1","state":"TASK_STATE_WORKING",
            "request":{},"result":None,"error":None,"created_at":"2026-08-15T00:00:00Z","updated_at":"2026-08-15T00:00:01Z",
            "worker_id":"worker-secret","lease_token":99,"lease_expires_at":"2026-08-15T00:01:00Z",
            "heartbeat_at":"2026-08-15T00:00:10Z","attempt_count":2,
        }

    def test_core_public_view_hides_execution_control_fields(self):
        v=public_task(self.task())
        for key in ("worker_id","lease_token","lease_expires_at","heartbeat_at"):
            self.assertNotIn(key,v)
        self.assertEqual(v["attempt_count"],2)

    def test_a2a_task_hides_fencing_material(self):
        v=to_a2a_task(self.task())
        text=str(v)
        self.assertNotIn("leaseToken",text)
        self.assertNotIn("worker-secret",text)
        self.assertEqual(v["metadata"]["attemptCount"],2)

    def test_public_view_does_not_mutate_internal_task(self):
        t=self.task(); v=public_task(t)
        self.assertEqual(t["lease_token"],99)
        self.assertNotIn("lease_token",v)


if __name__ == "__main__": unittest.main(verbosity=2)

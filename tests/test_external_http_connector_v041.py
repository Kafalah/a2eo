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
import urllib.request
from pathlib import Path

from connectors.capabilities import ConnectorCapabilities
from connectors.http import ConnectorTransportError, HTTPEnterpriseConnector
from connectors.spi import ConnectorDescriptor
from hosted.store import Store
from reliability.connector_runtime import execute_live_connector_effect, reconcile_connector_effect
from reliability.effects import DefinitiveNoEffect

ROOT = Path(__file__).resolve().parents[1]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def wait_health(url: str, timeout: float = 8.0) -> None:
    end = time.time() + timeout
    last = None
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=0.5) as r:
                if r.status == 200:
                    return
        except Exception as exc:
            last = exc
            time.sleep(0.05)
    raise RuntimeError(f"sandbox health timeout: {last!r}")


def descriptor(cap: ConnectorCapabilities) -> ConnectorDescriptor:
    return ConnectorDescriptor(
        "external-erp-sandbox",
        "ERP",
        frozenset({"purchase_order.create"}),
        operation_contracts={"purchase_order.create": cap},
    )


class ExternalHTTPConnectorV041Tests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="a2eo-ext-http-")
        cls.port = free_port()
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT)
        env["A2EO_EXTERNAL_SANDBOX_DB"] = f"{cls.tmp.name}/external.sqlite"
        env["A2EO_SANDBOX_TEST_FAULTS"] = "1"
        cls.proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "external_sandbox.app:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(cls.port),
            ],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        wait_health(f"{cls.base_url}/healthz")

    @classmethod
    def tearDownClass(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
                cls.proc.wait(timeout=3)
        cls.tmp.cleanup()

    def make_store(self):
        td = tempfile.TemporaryDirectory(prefix="a2eo-ext-local-")
        store = Store(f"{td.name}/local.sqlite")
        task, _ = store.create_task("tenant-a", {"job": "external-http"}, None)
        claim = store.claim_next("worker-a", lease_seconds=60)
        return td, store, task["task_id"], claim

    async def test_http_stable_effect_key_deduplicates_across_process_boundary(self):
        cap = ConnectorCapabilities(True, True, True, True)
        c = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(cap))
        a = await c.execute(operation="purchase_order.create", effect_key="http-dedupe-1", payload={"amount": 1})
        b = await c.execute(operation="purchase_order.create", effect_key="http-dedupe-1", payload={"amount": 1})
        self.assertEqual(a.external_ref, b.external_ref)

    async def test_post_commit_response_loss_reconciles_found(self):
        td, store, task_id, claim = self.make_store()
        try:
            cap = ConnectorCapabilities(False, True, False, False)
            faulty = HTTPEnterpriseConnector(
                base_url=self.base_url,
                descriptor=descriptor(cap),
                headers={"X-A2EO-Test-Fault": "commit_then_503"},
            )
            key = "http-response-loss-1"
            with self.assertRaises(ConnectorTransportError):
                await execute_live_connector_effect(
                    store=store,
                    task_id=task_id,
                    worker_id="worker-a",
                    lease_token=claim["lease_token"],
                    connector=faulty,
                    operation="purchase_order.create",
                    effect_key=key,
                    payload={"amount": 2},
                )
            self.assertEqual(store.get_effect(task_id, key)["status"], "RESERVED")
            clean = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(cap))
            result = await reconcile_connector_effect(
                store=store,
                task_id=task_id,
                connector=clean,
                operation="purchase_order.create",
                effect_key=key,
            )
            self.assertEqual(result.outcome, "CONFIRMED")
            self.assertEqual(store.get_effect(task_id, key)["status"], "COMPLETED")
        finally:
            td.cleanup()

    async def test_timeout_after_commit_reconciles_instead_of_blind_retry(self):
        td, store, task_id, claim = self.make_store()
        try:
            cap = ConnectorCapabilities(False, True, False, False)
            slow = HTTPEnterpriseConnector(
                base_url=self.base_url,
                descriptor=descriptor(cap),
                timeout=0.05,
                headers={"X-A2EO-Test-Fault": "delay_after_commit"},
            )
            key = "http-timeout-after-commit-1"
            with self.assertRaises(ConnectorTransportError):
                await execute_live_connector_effect(
                    store=store,
                    task_id=task_id,
                    worker_id="worker-a",
                    lease_token=claim["lease_token"],
                    connector=slow,
                    operation="purchase_order.create",
                    effect_key=key,
                    payload={"amount": 3},
                )
            clean = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(cap))
            result = await reconcile_connector_effect(
                store=store,
                task_id=task_id,
                connector=clean,
                operation="purchase_order.create",
                effect_key=key,
            )
            self.assertEqual(result.outcome, "CONFIRMED")
        finally:
            td.cleanup()

    async def test_no_lookup_contract_routes_to_manual_intervention(self):
        td, store, task_id, _claim = self.make_store()
        try:
            cap = ConnectorCapabilities(False, False, False, False)
            c = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(cap))
            key = "http-manual-1"
            store.reserve_effect(task_id, key, "purchase_order.create", {"amount": 4})
            result = await reconcile_connector_effect(
                store=store,
                task_id=task_id,
                connector=c,
                operation="purchase_order.create",
                effect_key=key,
            )
            self.assertEqual(result.outcome, "MANUAL_REVIEW")
            self.assertEqual(result.intervention.code, "LOOKUP_UNAVAILABLE")
        finally:
            td.cleanup()

    async def test_structured_rejection_is_known_no_effect(self):
        td, store, task_id, claim = self.make_store()
        try:
            cap = ConnectorCapabilities(False, False, False, False)
            c = HTTPEnterpriseConnector(
                base_url=self.base_url,
                descriptor=descriptor(cap),
                headers={"X-A2EO-Test-Fault": "reject_without_effect"},
            )
            key = "http-reject-1"
            with self.assertRaises(DefinitiveNoEffect):
                await execute_live_connector_effect(
                    store=store,
                    task_id=task_id,
                    worker_id="worker-a",
                    lease_token=claim["lease_token"],
                    connector=c,
                    operation="purchase_order.create",
                    effect_key=key,
                    payload={"amount": 5},
                )
            self.assertEqual(store.get_effect(task_id, key)["status"], "FAILED")
        finally:
            td.cleanup()


if __name__ == "__main__":
    unittest.main()

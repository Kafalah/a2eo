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
import uuid
from pathlib import Path

from connectors.capabilities import ConnectorCapabilities
from connectors.http import ConnectorTransportError, HTTPEnterpriseConnector
from connectors.spi import ConnectorDescriptor
from hosted.store import Store
from reliability.connector_runtime import (
    compensation_effect_key,
    execute_connector_compensation,
    execute_live_connector_effect,
    reconcile_connector_compensation,
)

ROOT = Path(__file__).resolve().parents[1]
OPERATION = "purchase_order.create"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_health(url: str, proc: subprocess.Popen[bytes], timeout: float = 10.0) -> None:
    deadline = time.time() + timeout
    last: Exception | None = None
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"sandbox exited during readiness with code {proc.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return
        except Exception as exc:  # pragma: no cover - diagnostic path
            last = exc
            time.sleep(0.05)
    raise RuntimeError(f"sandbox health timeout: {last!r}")


def descriptor(cap: ConnectorCapabilities) -> ConnectorDescriptor:
    return ConnectorDescriptor(
        "external-erp-sandbox-v042",
        "ERP",
        frozenset({OPERATION}),
        operation_contracts={OPERATION: cap},
    )


COMP_SAFE = ConnectorCapabilities(
    True,
    True,
    True,
    True,
    compensation_supports_stable_idempotency_key=True,
    compensation_supports_lookup_by_effect_key=True,
    compensation_not_found_proves_no_effect=True,
)
COMP_LOOKUP_WEAK = ConnectorCapabilities(
    True,
    True,
    True,
    True,
    compensation_supports_stable_idempotency_key=False,
    compensation_supports_lookup_by_effect_key=True,
    compensation_not_found_proves_no_effect=False,
)
COMP_NO_LOOKUP = ConnectorCapabilities(
    True,
    True,
    True,
    True,
    compensation_supports_stable_idempotency_key=False,
    compensation_supports_lookup_by_effect_key=False,
    compensation_not_found_proves_no_effect=False,
)


class ExternalCompensationV042Tests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="a2eo-ext-comp-")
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
        try:
            wait_health(f"{cls.base_url}/healthz", cls.proc)
        except Exception:
            cls._stop_process()
            cls.tmp.cleanup()
            raise

    @classmethod
    def _stop_process(cls):
        proc = getattr(cls, "proc", None)
        if proc is None or proc.poll() is not None:
            return
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3)

    @classmethod
    def tearDownClass(cls):
        cls._stop_process()
        cls.tmp.cleanup()

    def make_store(self):
        td = tempfile.TemporaryDirectory(prefix="a2eo-comp-local-")
        store = Store(f"{td.name}/local.sqlite")
        task, _ = store.create_task("tenant-a", {"job": "external-compensation"}, None)
        claim = store.claim_next("worker-a", lease_seconds=60)
        return td, store, task["task_id"], claim

    async def create_source(self, store, task_id, claim, cap, suffix: str):
        connector = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(cap))
        source_key = f"source-{suffix}-{uuid.uuid4().hex[:8]}"
        await execute_live_connector_effect(
            store=store,
            task_id=task_id,
            worker_id="worker-a",
            lease_token=claim["lease_token"],
            connector=connector,
            operation=OPERATION,
            effect_key=source_key,
            payload={"sku": "SPARE-42", "qty": 1},
        )
        return source_key

    async def test_compensation_stable_key_deduplicates_across_process_boundary(self):
        td, store, task_id, claim = self.make_store()
        try:
            source_key = await self.create_source(store, task_id, claim, COMP_SAFE, "dedupe")
            first = await execute_connector_compensation(
                store=store,
                task_id=task_id,
                worker_id="worker-a",
                lease_token=claim["lease_token"],
                connector=HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(COMP_SAFE)),
                operation=OPERATION,
                source_effect_key=source_key,
                reason="operator-approved cancellation",
            )
            second = await execute_connector_compensation(
                store=store,
                task_id=task_id,
                worker_id="worker-a",
                lease_token=claim["lease_token"],
                connector=HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(COMP_SAFE)),
                operation=OPERATION,
                source_effect_key=source_key,
                reason="operator-approved cancellation",
            )
            self.assertEqual(first.compensation_effect["external_ref"], second.compensation_effect["external_ref"])
            self.assertEqual(second.source_effect["status"], "COMPENSATED")
            source = store.get_effect(task_id, source_key)
            direct = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(COMP_SAFE))
            with self.assertRaises(ConnectorTransportError):
                await direct.compensate(
                    operation=OPERATION,
                    effect_key="forked-compensation-key",
                    external_ref=source["external_ref"],
                    reason="operator-approved cancellation",
                    payload={},
                )
        finally:
            td.cleanup()

    async def test_compensation_response_loss_after_commit_reconciles_found(self):
        td, store, task_id, claim = self.make_store()
        try:
            source_key = await self.create_source(store, task_id, claim, COMP_LOOKUP_WEAK, "503")
            faulty = HTTPEnterpriseConnector(
                base_url=self.base_url,
                descriptor=descriptor(COMP_LOOKUP_WEAK),
                headers={"X-A2EO-Test-Fault": "compensation_commit_then_503"},
            )
            with self.assertRaises(ConnectorTransportError):
                await execute_connector_compensation(
                    store=store,
                    task_id=task_id,
                    worker_id="worker-a",
                    lease_token=claim["lease_token"],
                    connector=faulty,
                    operation=OPERATION,
                    source_effect_key=source_key,
                    reason="cancel after downstream rejection",
                )
            key = compensation_effect_key(source_key)
            self.assertEqual(store.get_effect(task_id, key)["status"], "RESERVED")
            self.assertEqual(store.get_effect(task_id, source_key)["status"], "COMPLETED")

            clean = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(COMP_LOOKUP_WEAK))
            result = await reconcile_connector_compensation(
                store=store,
                task_id=task_id,
                connector=clean,
                operation=OPERATION,
                source_effect_key=source_key,
            )
            self.assertEqual(result.outcome, "CONFIRMED")
            self.assertEqual(store.get_effect(task_id, key)["status"], "COMPLETED")
            self.assertEqual(store.get_effect(task_id, source_key)["status"], "COMPENSATED")
        finally:
            td.cleanup()

    async def test_compensation_timeout_after_commit_reconciles_without_blind_retry(self):
        td, store, task_id, claim = self.make_store()
        try:
            source_key = await self.create_source(store, task_id, claim, COMP_LOOKUP_WEAK, "timeout")
            slow = HTTPEnterpriseConnector(
                base_url=self.base_url,
                descriptor=descriptor(COMP_LOOKUP_WEAK),
                timeout=0.05,
                headers={"X-A2EO-Test-Fault": "compensation_delay_after_commit"},
            )
            with self.assertRaises(ConnectorTransportError):
                await execute_connector_compensation(
                    store=store,
                    task_id=task_id,
                    worker_id="worker-a",
                    lease_token=claim["lease_token"],
                    connector=slow,
                    operation=OPERATION,
                    source_effect_key=source_key,
                    reason="timeout-window test",
                )
            key = compensation_effect_key(source_key)
            self.assertEqual(store.get_effect(task_id, key)["status"], "RESERVED")
            clean = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(COMP_LOOKUP_WEAK))
            result = await reconcile_connector_compensation(
                store=store,
                task_id=task_id,
                connector=clean,
                operation=OPERATION,
                source_effect_key=source_key,
            )
            self.assertEqual(result.outcome, "CONFIRMED")
            self.assertEqual(store.get_effect(task_id, source_key)["status"], "COMPENSATED")
        finally:
            td.cleanup()

    async def test_compensation_commit_with_no_lookup_routes_to_durable_manual(self):
        td, store, task_id, claim = self.make_store()
        try:
            source_key = await self.create_source(store, task_id, claim, COMP_NO_LOOKUP, "manual")
            faulty = HTTPEnterpriseConnector(
                base_url=self.base_url,
                descriptor=descriptor(COMP_NO_LOOKUP),
                headers={"X-A2EO-Test-Fault": "compensation_commit_then_503"},
            )
            with self.assertRaises(ConnectorTransportError):
                await execute_connector_compensation(
                    store=store,
                    task_id=task_id,
                    worker_id="worker-a",
                    lease_token=claim["lease_token"],
                    connector=faulty,
                    operation=OPERATION,
                    source_effect_key=source_key,
                    reason="unknown compensation",
                )
            clean = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(COMP_NO_LOOKUP))
            result = await reconcile_connector_compensation(
                store=store,
                task_id=task_id,
                connector=clean,
                operation=OPERATION,
                source_effect_key=source_key,
            )
            self.assertEqual(result.outcome, "MANUAL_REVIEW")
            self.assertEqual(result.intervention.code, "COMPENSATION_LOOKUP_UNAVAILABLE")
            again = await reconcile_connector_compensation(
                store=store,
                task_id=task_id,
                connector=clean,
                operation=OPERATION,
                source_effect_key=source_key,
            )
            self.assertEqual(result.intervention.intervention_id, again.intervention.intervention_id)
        finally:
            td.cleanup()

    async def test_weak_compensation_not_found_does_not_prove_no_effect(self):
        td, store, task_id, claim = self.make_store()
        try:
            source_key = await self.create_source(store, task_id, claim, COMP_LOOKUP_WEAK, "weak-nf")
            source = store.get_effect(task_id, source_key)
            key = compensation_effect_key(source_key)
            store.reserve_effect(
                task_id,
                key,
                f"{OPERATION}.compensate",
                {
                    "source_effect_key": source_key,
                    "source_external_ref": source["external_ref"],
                    "reason": "never sent",
                    "payload": {},
                },
            )
            connector = HTTPEnterpriseConnector(base_url=self.base_url, descriptor=descriptor(COMP_LOOKUP_WEAK))
            result = await reconcile_connector_compensation(
                store=store,
                task_id=task_id,
                connector=connector,
                operation=OPERATION,
                source_effect_key=source_key,
            )
            self.assertEqual(result.outcome, "MANUAL_REVIEW")
            self.assertEqual(store.get_effect(task_id, key)["status"], "RESERVED")
        finally:
            td.cleanup()


if __name__ == "__main__":
    unittest.main()

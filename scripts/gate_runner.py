# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for candidate in (str(ROOT), str(SRC)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)


def suite_count(name: str) -> int:
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    return suite.countTestCases()


def _process_group_alive(pgid: int) -> bool:
    if os.name != "posix":
        return False
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _stop_process_tree(proc: subprocess.Popen[bytes]) -> None:
    """Reap the suite process and its process group, even if the leader exited.

    This intentionally does not use stdout/stderr PIPEs: historical Integration
    failures included pipe backpressure and orphaned grandchildren.
    """
    if os.name == "posix":
        pgid = proc.pid
        if _process_group_alive(pgid):
            try:
                os.killpg(pgid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline and _process_group_alive(pgid):
                time.sleep(0.05)
            if _process_group_alive(pgid):
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        if proc.poll() is None:
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)
        return

    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3)


def _group_quiescent_after_exit(proc: subprocess.Popen[bytes], grace: float = 0.35) -> bool:
    """True only when no process remains in the suite's POSIX process group."""
    if os.name != "posix":
        return True
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline:
        if not _process_group_alive(proc.pid):
            return True
        time.sleep(0.05)
    return not _process_group_alive(proc.pid)


def _spawn_suite(suite: str, env: dict[str, str], *, output: BinaryIO | None = None) -> subprocess.Popen[bytes]:
    return subprocess.Popen(
        [sys.executable, "-m", "unittest", suite, "-v"],
        env=env,
        stdout=output,
        stderr=subprocess.STDOUT if output is not None else None,
        start_new_session=(os.name == "posix"),
    )


def _print_temp_output(output: BinaryIO) -> None:
    output.flush()
    output.seek(0)
    sys.stdout.write(output.read().decode("utf-8", errors="replace"))
    sys.stdout.flush()


def run_gate(*, label: str, suites: Sequence[str], expected_total: int, suite_timeout: float) -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(SRC), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    total = 0
    for suite in suites:
        count = suite_count(suite)
        print(f"=== {suite} ({count}) ===", flush=True)
        proc = _spawn_suite(suite, env)
        try:
            rc = proc.wait(timeout=suite_timeout)
        except subprocess.TimeoutExpired:
            print(f"{label} GATE FAIL: {suite} exceeded {suite_timeout:.0f}s", file=sys.stderr)
            _stop_process_tree(proc)
            return 124
        if not _group_quiescent_after_exit(proc):
            print(f"{label} GATE FAIL: {suite} left processes alive after test exit", file=sys.stderr)
            _stop_process_tree(proc)
            return 125
        if rc:
            _stop_process_tree(proc)
            return rc
        total += count
    print(f"{label} GATE PASS: {total} tests")
    if total != expected_total:
        print(
            f"{label} GATE FAIL: discovered {total} tests but release manifest expects {expected_total}",
            file=sys.stderr,
        )
        return 4
    return 0


@dataclass
class _RunningSuite:
    name: str
    count: int
    proc: subprocess.Popen[bytes]
    output: BinaryIO
    deadline: float


def run_gate_parallel(
    *, label: str, suites: Sequence[str], expected_total: int, suite_timeout: float
) -> int:
    """Run isolated suites concurrently without PIPE backpressure.

    Used only where suites are designed to be process/port isolated. This lowers
    Integration wall time while retaining one process group per suite and strict
    orphan detection/cleanup.
    """
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(SRC), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    running: list[_RunningSuite] = []
    total = 0
    try:
        for suite in suites:
            count = suite_count(suite)
            print(f"=== {suite} ({count}) [parallel isolated suite] ===", flush=True)
            output = tempfile.TemporaryFile(mode="w+b")
            proc = _spawn_suite(suite, env, output=output)
            running.append(
                _RunningSuite(
                    name=suite,
                    count=count,
                    proc=proc,
                    output=output,
                    deadline=time.monotonic() + suite_timeout,
                )
            )

        pending = set(range(len(running)))
        while pending:
            now = time.monotonic()
            for idx in list(pending):
                item = running[idx]
                rc = item.proc.poll()
                if rc is None:
                    if now > item.deadline:
                        print(
                            f"{label} GATE FAIL: {item.name} exceeded {suite_timeout:.0f}s",
                            file=sys.stderr,
                        )
                        for other in running:
                            _stop_process_tree(other.proc)
                        for completed in running:
                            _print_temp_output(completed.output)
                        return 124
                    continue

                pending.remove(idx)
                _print_temp_output(item.output)
                if not _group_quiescent_after_exit(item.proc):
                    print(
                        f"{label} GATE FAIL: {item.name} left processes alive after test exit",
                        file=sys.stderr,
                    )
                    for other in running:
                        _stop_process_tree(other.proc)
                    return 125
                if rc:
                    for other_idx in pending:
                        _stop_process_tree(running[other_idx].proc)
                    return rc
                total += item.count
            if pending:
                time.sleep(0.05)
    finally:
        for item in running:
            if item.proc.poll() is None:
                _stop_process_tree(item.proc)
            item.output.close()

    print(f"{label} GATE PASS: {total} tests")
    if total != expected_total:
        print(
            f"{label} GATE FAIL: discovered {total} tests but release manifest expects {expected_total}",
            file=sys.stderr,
        )
        return 4
    return 0

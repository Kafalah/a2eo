# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import asyncio
import os
import socket
import uuid

from .config import get_settings
from .engine import Engine
from .models import TaskState
from .store import LeaseLost, StateConflict, Store


async def _heartbeat_loop(store: Store, task: dict, settings, stop: asyncio.Event) -> None:
    interval=max(0.05, min(settings.worker_heartbeat_seconds, settings.worker_lease_seconds / 3))
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
            return
        except asyncio.TimeoutError:
            ok=store.heartbeat(task['task_id'], task['worker_id'], task['lease_token'], lease_seconds=settings.worker_lease_seconds)
            if not ok:
                # A newer worker owns the fencing token or the lease expired.
                stop.set()
                return


async def _run_task(store: Store, engine: Engine, settings, task: dict) -> None:
    stop=asyncio.Event()
    hb=asyncio.create_task(_heartbeat_loop(store,task,settings,stop))
    try:
        await engine.process(task)
    except LeaseLost:
        # Stale workers are fenced; never convert lease loss into a task failure.
        try: store.event(task['task_id'],'worker.fenced',{'worker_id':task['worker_id'],'lease_token':task['lease_token']})
        except Exception: pass
    except Exception as exc:
        try:
            store.set_state(task['task_id'], TaskState.FAILED,
                            error={'code':'WORKER_EXCEPTION','detail':repr(exc)},
                            expected_states={TaskState.WORKING},
                            worker_id=task['worker_id'], lease_token=task['lease_token'])
        except (StateConflict, LeaseLost):
            try: store.event(task['task_id'],'worker.failure_state_conflict',{'error':repr(exc)})
            except Exception: pass
    finally:
        stop.set()
        try: await hb
        except Exception: pass


async def loop(once: bool = False) -> None:
    s=get_settings(); store=Store(s.db_path)
    worker_id=os.getenv('A2EO_WORKER_ID',f"worker-{socket.gethostname()}-{uuid.uuid4().hex[:6]}")
    engine=Engine(store,s)
    while True:
        task=store.claim_next(worker_id, lease_seconds=s.worker_lease_seconds, max_attempts=s.worker_max_attempts)
        if task:
            await _run_task(store,engine,s,task)
        elif once:
            return
        else:
            await asyncio.sleep(s.poll_interval)


def main() -> None:
    p=argparse.ArgumentParser(description='A2EO reliable hosted worker / 可靠托管任务 Worker')
    p.add_argument('--once',action='store_true')
    a=p.parse_args(); asyncio.run(loop(a.once))

if __name__=='__main__': main()

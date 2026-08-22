# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from .models import TaskState


def now_dt() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')


def now() -> str:
    return iso(now_dt())


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode('utf-8')).hexdigest()


class IdempotencyConflict(RuntimeError):
    pass


class StateConflict(RuntimeError):
    def __init__(self, task_id: str, current: str, target: str, expected: Iterable[str]):
        super().__init__(f'invalid task transition {task_id}: {current} -> {target}')
        self.task_id = task_id
        self.current = current
        self.target = target
        self.expected = tuple(expected)


class LeaseLost(RuntimeError):
    def __init__(self, task_id: str):
        super().__init__(f'worker lease lost for {task_id}')
        self.task_id = task_id


class EffectConflict(RuntimeError):
    pass


ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    TaskState.SUBMITTED.value: {TaskState.WORKING.value, TaskState.CANCELED.value},
    TaskState.WORKING.value: {TaskState.INPUT_REQUIRED.value, TaskState.COMPLETED.value, TaskState.FAILED.value},
    TaskState.INPUT_REQUIRED.value: {TaskState.COMPLETED.value, TaskState.REJECTED.value, TaskState.CANCELED.value},
    TaskState.COMPLETED.value: set(),
    TaskState.FAILED.value: set(),
    TaskState.CANCELED.value: set(),
    TaskState.REJECTED.value: set(),
}


class Store:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.init_schema()

    @contextmanager
    def conn(self):
        c = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            c.row_factory = sqlite3.Row
            c.execute('PRAGMA journal_mode=WAL')
            c.execute('PRAGMA foreign_keys=ON')
            c.execute('PRAGMA busy_timeout=10000')
            yield c
        finally:
            c.close()

    def _ensure_column(self, c: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
        cols = {r[1] for r in c.execute(f'PRAGMA table_info({table})').fetchall()}
        if column not in cols:
            c.execute(f'ALTER TABLE {table} ADD COLUMN {column} {ddl}')

    def init_schema(self) -> None:
        with self.conn() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS tasks (
              task_id TEXT PRIMARY KEY,
              tenant_id TEXT NOT NULL,
              trace_id TEXT NOT NULL,
              state TEXT NOT NULL,
              request_json TEXT NOT NULL,
              request_hash TEXT,
              result_json TEXT,
              error_json TEXT,
              idem_key TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              worker_id TEXT,
              lease_token INTEGER NOT NULL DEFAULT 0,
              lease_expires_at TEXT,
              heartbeat_at TEXT,
              attempt_count INTEGER NOT NULL DEFAULT 0
            );
            CREATE UNIQUE INDEX IF NOT EXISTS ux_task_idem
              ON tasks(tenant_id, idem_key) WHERE idem_key IS NOT NULL;
            CREATE INDEX IF NOT EXISTS ix_tasks_claim
              ON tasks(state, lease_expires_at, created_at);
            CREATE TABLE IF NOT EXISTS events (
              event_id INTEGER PRIMARY KEY AUTOINCREMENT,
              task_id TEXT NOT NULL,
              trace_id TEXT NOT NULL,
              event_type TEXT NOT NULL,
              detail_json TEXT NOT NULL,
              created_at TEXT NOT NULL,
              prev_hash TEXT,
              event_hash TEXT,
              FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS agents (
              agent_id TEXT PRIMARY KEY,
              role TEXT NOT NULL,
              endpoint TEXT NOT NULL,
              enabled INTEGER NOT NULL,
              metadata_json TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS remote_messages (
              task_id TEXT NOT NULL,
              message_id TEXT NOT NULL,
              sender_agent_id TEXT NOT NULL,
              received_at TEXT NOT NULL,
              PRIMARY KEY(task_id, message_id),
              FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS effects (
              effect_id TEXT PRIMARY KEY,
              task_id TEXT NOT NULL,
              effect_key TEXT NOT NULL,
              effect_type TEXT NOT NULL,
              status TEXT NOT NULL,
              request_hash TEXT NOT NULL,
              request_json TEXT NOT NULL,
              execution_context_json TEXT,
              execution_context_hash TEXT,
              external_ref TEXT,
              result_json TEXT,
              compensation_json TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              UNIQUE(task_id, effect_key),
              FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS manual_interventions (
              intervention_id TEXT PRIMARY KEY,
              task_id TEXT NOT NULL,
              effect_key TEXT NOT NULL,
              status TEXT NOT NULL,
              code TEXT NOT NULL,
              summary TEXT NOT NULL,
              required_action TEXT NOT NULL,
              prohibited_automatic_action TEXT NOT NULL,
              allowed_resolutions_json TEXT NOT NULL,
              known_facts_json TEXT NOT NULL,
              unknown_facts_json TEXT NOT NULL,
              evidence_json TEXT NOT NULL,
              resolution_json TEXT,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              FOREIGN KEY(task_id) REFERENCES tasks(task_id) ON DELETE CASCADE
            );
            CREATE UNIQUE INDEX IF NOT EXISTS ux_manual_intervention_open
              ON manual_interventions(task_id, effect_key) WHERE status='OPEN';
            CREATE INDEX IF NOT EXISTS ix_manual_intervention_task
              ON manual_interventions(task_id, status, created_at);
            CREATE TABLE IF NOT EXISTS delegation_grants (
              grant_id TEXT PRIMARY KEY,
              tenant_id TEXT NOT NULL,
              issuer_principal TEXT NOT NULL,
              delegate_agent_id TEXT NOT NULL,
              status TEXT NOT NULL,
              allowed_actions_json TEXT NOT NULL,
              resource_prefixes_json TEXT NOT NULL,
              max_amount REAL,
              currency TEXT,
              expires_at TEXT NOT NULL,
              metadata_json TEXT NOT NULL,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ix_delegation_subject
              ON delegation_grants(tenant_id, delegate_agent_id, status);
            ''')
            for col, ddl in (
                ('request_hash', 'TEXT'),
                ('lease_token', 'INTEGER NOT NULL DEFAULT 0'),
                ('lease_expires_at', 'TEXT'),
                ('heartbeat_at', 'TEXT'),
                ('attempt_count', 'INTEGER NOT NULL DEFAULT 0'),
            ):
                self._ensure_column(c, 'tasks', col, ddl)
            self._ensure_column(c, 'events', 'prev_hash', 'TEXT')
            self._ensure_column(c, 'events', 'event_hash', 'TEXT')
            self._ensure_column(c, 'effects', 'execution_context_json', 'TEXT')
            self._ensure_column(c, 'effects', 'execution_context_hash', 'TEXT')

    # ---- Agent registry -------------------------------------------------
    def seed_agents(self, agents: list[dict[str, Any]]) -> None:
        with self.conn() as c:
            for a in agents:
                c.execute('''
                INSERT INTO agents(agent_id, role, endpoint, enabled, metadata_json, updated_at)
                VALUES(?,?,?,?,?,?)
                ON CONFLICT(agent_id) DO UPDATE SET
                  role=excluded.role, endpoint=excluded.endpoint, enabled=excluded.enabled,
                  metadata_json=excluded.metadata_json, updated_at=excluded.updated_at
                ''', (a['agent_id'], a['role'], a['endpoint'], 1 if a.get('enabled', True) else 0,
                      json.dumps(a.get('metadata', {}), ensure_ascii=False), now()))

    def upsert_agent(self, a: dict[str, Any]) -> dict[str, Any]:
        self.seed_agents([a])
        return self.get_agent(a['agent_id'])

    def get_agent(self, agent_id: str) -> dict[str, Any]:
        with self.conn() as c:
            r = c.execute('SELECT * FROM agents WHERE agent_id=?', (agent_id,)).fetchone()
        if not r:
            raise KeyError(agent_id)
        return {'agent_id': r['agent_id'], 'role': r['role'], 'endpoint': r['endpoint'],
                'enabled': bool(r['enabled']), 'metadata': json.loads(r['metadata_json']), 'updated_at': r['updated_at']}

    def list_agents(self, role: str | None = None, enabled_only: bool = False) -> list[dict[str, Any]]:
        q = 'SELECT * FROM agents WHERE 1=1'; args: list[Any] = []
        if role:
            q += ' AND role=?'; args.append(role)
        if enabled_only:
            q += ' AND enabled=1'
        q += ' ORDER BY role, agent_id'
        with self.conn() as c:
            rows = c.execute(q, args).fetchall()
        return [{'agent_id': r['agent_id'], 'role': r['role'], 'endpoint': r['endpoint'],
                 'enabled': bool(r['enabled']), 'metadata': json.loads(r['metadata_json']), 'updated_at': r['updated_at']} for r in rows]

    # ---- Tamper-evident audit chain -----------------------------------
    def _event_hash(self, *, task_id: str, trace_id: str, event_type: str, detail_json: str, created_at: str, prev_hash: str) -> str:
        material = '|'.join((task_id, trace_id, event_type, detail_json, created_at, prev_hash))
        return hashlib.sha256(material.encode('utf-8')).hexdigest()

    def _append_event(self, c: sqlite3.Connection, task_id: str, trace_id: str, event_type: str, detail: dict[str, Any], ts: str) -> None:
        detail_json = canonical_json(detail)
        prev = c.execute('SELECT event_hash FROM events WHERE task_id=? ORDER BY event_id DESC LIMIT 1', (task_id,)).fetchone()
        prev_hash = prev[0] if prev and prev[0] else 'GENESIS'
        event_hash = self._event_hash(task_id=task_id, trace_id=trace_id, event_type=event_type,
                                      detail_json=detail_json, created_at=ts, prev_hash=prev_hash)
        c.execute('INSERT INTO events(task_id,trace_id,event_type,detail_json,created_at,prev_hash,event_hash) VALUES(?,?,?,?,?,?,?)',
                  (task_id, trace_id, event_type, detail_json, ts, prev_hash, event_hash))

    # ---- Task lifecycle + idempotency ---------------------------------
    def create_task(self, tenant_id: str, request: dict[str, Any], idem_key: str | None) -> tuple[dict[str, Any], bool]:
        request_hash = digest(request)
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                if idem_key:
                    old = c.execute('SELECT * FROM tasks WHERE tenant_id=? AND idem_key=?', (tenant_id, idem_key)).fetchone()
                    if old:
                        old_hash = old['request_hash'] or digest(json.loads(old['request_json']))
                        if not hmac.compare_digest(old_hash, request_hash):
                            raise IdempotencyConflict('same Idempotency-Key used with a different request body')
                        c.execute('COMMIT')
                        return self._task_row(old), True
                task_id = f'task-{uuid.uuid4().hex[:16]}'; trace_id = f'trace-{uuid.uuid4().hex[:16]}'; ts = now()
                c.execute('''INSERT INTO tasks(task_id,tenant_id,trace_id,state,request_json,request_hash,idem_key,created_at,updated_at)
                             VALUES(?,?,?,?,?,?,?,?,?)''',
                          (task_id, tenant_id, trace_id, TaskState.SUBMITTED.value, canonical_json(request), request_hash, idem_key, ts, ts))
                self._append_event(c, task_id, trace_id, 'task.submitted', {'request_hash': request_hash}, ts)
                row = c.execute('SELECT * FROM tasks WHERE task_id=?', (task_id,)).fetchone()
                c.execute('COMMIT')
                return self._task_row(row), False
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

    def _task_row(self, r: sqlite3.Row) -> dict[str, Any]:
        return {
            'task_id': r['task_id'], 'tenant_id': r['tenant_id'], 'trace_id': r['trace_id'], 'state': r['state'],
            'request': json.loads(r['request_json']), 'result': json.loads(r['result_json']) if r['result_json'] else None,
            'error': json.loads(r['error_json']) if r['error_json'] else None,
            'created_at': r['created_at'], 'updated_at': r['updated_at'], 'worker_id': r['worker_id'],
            'lease_token': int(r['lease_token'] or 0), 'lease_expires_at': r['lease_expires_at'],
            'heartbeat_at': r['heartbeat_at'], 'attempt_count': int(r['attempt_count'] or 0),
        }

    def get_task(self, task_id: str, tenant_id: str | None = None) -> dict[str, Any]:
        q = 'SELECT * FROM tasks WHERE task_id=?'; args: list[Any] = [task_id]
        if tenant_id is not None:
            q += ' AND tenant_id=?'; args.append(tenant_id)
        with self.conn() as c:
            r = c.execute(q, args).fetchone()
        if not r:
            raise KeyError(task_id)
        return self._task_row(r)

    def list_tasks(self, tenant_id: str, limit: int = 50) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 100))
        with self.conn() as c:
            rows = c.execute('SELECT * FROM tasks WHERE tenant_id=? ORDER BY created_at DESC LIMIT ?', (tenant_id, limit)).fetchall()
        return [self._task_row(r) for r in rows]

    def _dead_letter_exhausted(self, c: sqlite3.Connection, max_attempts: int, ts: str) -> int:
        rows = c.execute('''SELECT * FROM tasks
                            WHERE state=? AND lease_expires_at IS NOT NULL AND lease_expires_at<=? AND attempt_count>=?''',
                         (TaskState.WORKING.value, ts, max_attempts)).fetchall()
        count = 0
        for r in rows:
            err = {'code': 'WORKER_ATTEMPTS_EXHAUSTED', 'attempt_count': int(r['attempt_count']), 'max_attempts': max_attempts}
            c.execute('''UPDATE tasks SET state=?, error_json=?, updated_at=?, worker_id=NULL, lease_expires_at=NULL
                         WHERE task_id=? AND state=? AND lease_token=?''',
                      (TaskState.FAILED.value, canonical_json(err), ts, r['task_id'], TaskState.WORKING.value, r['lease_token']))
            self._append_event(c, r['task_id'], r['trace_id'], 'task.dead_lettered', err, ts)
            count += 1
        return count

    def claim_next(self, worker_id: str, *, lease_seconds: float = 30.0, max_attempts: int = 3) -> dict[str, Any] | None:
        """Claim SUBMITTED work or safely reclaim expired WORKING work.

        `lease_token` is a fencing token. Every reclaim increments it; stale workers
        cannot finalize a task with an older token.
        """
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                ts_dt = now_dt(); ts = iso(ts_dt)
                self._dead_letter_exhausted(c, max_attempts, ts)
                r = c.execute('''SELECT * FROM tasks
                    WHERE state=?
                       OR (state=? AND lease_expires_at IS NOT NULL AND lease_expires_at<=? AND attempt_count<?)
                    ORDER BY CASE WHEN state=? THEN 0 ELSE 1 END, created_at
                    LIMIT 1''',
                    (TaskState.SUBMITTED.value, TaskState.WORKING.value, ts, max_attempts, TaskState.SUBMITTED.value)).fetchone()
                if not r:
                    c.execute('COMMIT')
                    return None
                new_token = int(r['lease_token'] or 0) + 1
                attempts = int(r['attempt_count'] or 0) + 1
                lease_exp = iso(ts_dt + timedelta(seconds=lease_seconds))
                if r['state'] == TaskState.SUBMITTED.value:
                    changed = c.execute('''UPDATE tasks SET state=?, worker_id=?, lease_token=?, lease_expires_at=?, heartbeat_at=?,
                                            attempt_count=?, updated_at=? WHERE task_id=? AND state=?''',
                                        (TaskState.WORKING.value, worker_id, new_token, lease_exp, ts, attempts, ts,
                                         r['task_id'], TaskState.SUBMITTED.value)).rowcount
                    ev = 'task.working'
                else:
                    changed = c.execute('''UPDATE tasks SET worker_id=?, lease_token=?, lease_expires_at=?, heartbeat_at=?,
                                            attempt_count=?, updated_at=?
                                           WHERE task_id=? AND state=? AND lease_token=? AND lease_expires_at<=?''',
                                        (worker_id, new_token, lease_exp, ts, attempts, ts, r['task_id'], TaskState.WORKING.value,
                                         r['lease_token'], ts)).rowcount
                    ev = 'task.lease_reclaimed'
                if changed != 1:
                    c.execute('ROLLBACK')
                    return None
                self._append_event(c, r['task_id'], r['trace_id'], ev,
                                   {'worker_id': worker_id, 'lease_token': new_token, 'attempt_count': attempts,
                                    'lease_expires_at': lease_exp}, ts)
                row = c.execute('SELECT * FROM tasks WHERE task_id=?', (r['task_id'],)).fetchone()
                c.execute('COMMIT')
                return self._task_row(row)
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

    def assert_lease(self, task_id: str, worker_id: str, lease_token: int) -> None:
        ts=now()
        with self.conn() as c:
            r=c.execute("SELECT state,worker_id,lease_token,lease_expires_at FROM tasks WHERE task_id=?",(task_id,)).fetchone()
        if not r:
            raise KeyError(task_id)
        if (r["state"] != TaskState.WORKING.value or r["worker_id"] != worker_id
                or int(r["lease_token"] or 0) != int(lease_token)
                or not r["lease_expires_at"] or r["lease_expires_at"] <= ts):
            raise LeaseLost(task_id)

    def heartbeat(self, task_id: str, worker_id: str, lease_token: int, *, lease_seconds: float = 30.0) -> bool:
        ts_dt = now_dt(); ts = iso(ts_dt); new_exp = iso(ts_dt + timedelta(seconds=lease_seconds))
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                row = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()
                if not row:
                    raise KeyError(task_id)
                changed = c.execute('''UPDATE tasks SET lease_expires_at=?, heartbeat_at=?, updated_at=?
                    WHERE task_id=? AND state=? AND worker_id=? AND lease_token=?
                      AND lease_expires_at IS NOT NULL AND lease_expires_at>?''',
                    (new_exp, ts, ts, task_id, TaskState.WORKING.value, worker_id, lease_token, ts)).rowcount
                if changed == 1:
                    self._append_event(c, task_id, row['trace_id'], 'worker.heartbeat',
                                       {'worker_id': worker_id, 'lease_token': lease_token, 'lease_expires_at': new_exp}, ts)
                    c.execute('COMMIT')
                    return True
                c.execute('ROLLBACK')
                return False
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

    def set_state(self, task_id: str, state: TaskState, *, result: dict[str, Any] | None = None,
                  error: dict[str, Any] | None = None, event_type: str | None = None, detail: dict[str, Any] | None = None,
                  expected_states: set[TaskState] | None = None, worker_id: str | None = None,
                  lease_token: int | None = None) -> None:
        ts = now(); event_type = event_type or f"task.{state.value.removeprefix('TASK_STATE_').lower()}"
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                row = c.execute('SELECT * FROM tasks WHERE task_id=?', (task_id,)).fetchone()
                if not row:
                    raise KeyError(task_id)
                current = row['state']
                expected_values = {x.value for x in expected_states} if expected_states else {s for s, targets in ALLOWED_TRANSITIONS.items() if state.value in targets}
                if current not in expected_values or state.value not in ALLOWED_TRANSITIONS.get(current, set()):
                    raise StateConflict(task_id, current, state.value, expected_values)
                if worker_id is not None or lease_token is not None:
                    if row['worker_id'] != worker_id or int(row['lease_token'] or 0) != int(lease_token or -1):
                        raise LeaseLost(task_id)
                    lease_exp = row['lease_expires_at']
                    if not lease_exp or lease_exp <= ts:
                        raise LeaseLost(task_id)
                result_json = canonical_json(result) if result is not None else row['result_json']
                error_json = canonical_json(error) if error is not None else row['error_json']
                q = '''UPDATE tasks SET state=?, result_json=?, error_json=?, updated_at=?,
                       worker_id=NULL, lease_expires_at=NULL, heartbeat_at=NULL
                       WHERE task_id=? AND state=?'''
                args: list[Any] = [state.value, result_json, error_json, ts, task_id, current]
                if worker_id is not None or lease_token is not None:
                    q += ' AND worker_id=? AND lease_token=?'
                    args += [worker_id, lease_token]
                changed = c.execute(q, args).rowcount
                if changed != 1:
                    if worker_id is not None or lease_token is not None:
                        raise LeaseLost(task_id)
                    raise StateConflict(task_id, current, state.value, expected_values)
                self._append_event(c, task_id, row['trace_id'], event_type, detail or result or error or {}, ts)
                c.execute('COMMIT')
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

    def event(self, task_id: str, event_type: str, detail: dict[str, Any]) -> None:
        ts = now()
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                r = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()
                if not r:
                    raise KeyError(task_id)
                self._append_event(c, task_id, r[0], event_type, detail, ts)
                c.execute('COMMIT')
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

    def events(self, task_id: str, tenant_id: str | None = None) -> list[dict[str, Any]]:
        self.get_task(task_id, tenant_id)
        with self.conn() as c:
            rows = c.execute('SELECT * FROM events WHERE task_id=? ORDER BY event_id', (task_id,)).fetchall()
        return [{'event_id': r['event_id'], 'task_id': r['task_id'], 'trace_id': r['trace_id'], 'type': r['event_type'],
                 'detail': json.loads(r['detail_json']), 'created_at': r['created_at'], 'prev_hash': r['prev_hash'],
                 'event_hash': r['event_hash']} for r in rows]

    def verify_event_chain(self, task_id: str, tenant_id: str | None = None) -> bool:
        rows = self.events(task_id, tenant_id); prev = 'GENESIS'
        for r in rows:
            if not r.get('event_hash') or r.get('prev_hash') != prev:
                return False
            detail_json = canonical_json(r['detail'])
            expected = self._event_hash(task_id=r['task_id'], trace_id=r['trace_id'], event_type=r['type'],
                                        detail_json=detail_json, created_at=r['created_at'], prev_hash=prev)
            if not hmac.compare_digest(expected, r['event_hash']):
                return False
            prev = r['event_hash']
        return True

    def record_remote_message(self, task_id: str, message_id: str, sender_agent_id: str) -> bool:
        try:
            with self.conn() as c:
                c.execute('INSERT INTO remote_messages(task_id,message_id,sender_agent_id,received_at) VALUES(?,?,?,?)',
                          (task_id, message_id, sender_agent_id, now()))
            return True
        except sqlite3.IntegrityError:
            return False

    # ---- Trusted delegation registry -------------------------------------
    def put_delegation(self, grant: dict[str, Any]) -> dict[str, Any]:
        from governance.operation import CanonicalOperationError, canonical_decimal, normalize_amount, normalize_currency

        ts = now()
        required = {"grant_id", "tenant_id", "issuer_principal", "delegate_agent_id", "allowed_actions", "expires_at"}
        missing = sorted(required - set(grant))
        if missing:
            raise ValueError(f"missing delegation fields: {missing}")
        try:
            max_amount = normalize_amount(grant.get("max_amount"))
            grant_currency = normalize_currency(grant.get("currency"), required=max_amount is not None)
            if max_amount is None and grant_currency is not None:
                raise CanonicalOperationError("delegation currency cannot be supplied without max_amount")
        except CanonicalOperationError as exc:
            raise ValueError(f"invalid delegation money constraint: {exc}") from exc
        sql = '''INSERT INTO delegation_grants(
                grant_id,tenant_id,issuer_principal,delegate_agent_id,status,allowed_actions_json,resource_prefixes_json,
                max_amount,currency,expires_at,metadata_json,created_at,updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(grant_id) DO UPDATE SET
              tenant_id=excluded.tenant_id, issuer_principal=excluded.issuer_principal, delegate_agent_id=excluded.delegate_agent_id,
              status=excluded.status, allowed_actions_json=excluded.allowed_actions_json, resource_prefixes_json=excluded.resource_prefixes_json,
              max_amount=excluded.max_amount, currency=excluded.currency, expires_at=excluded.expires_at,
              metadata_json=excluded.metadata_json, updated_at=excluded.updated_at'''
        with self._lock, self.conn() as c:
            c.execute(sql, (
                grant['grant_id'], grant['tenant_id'], grant['issuer_principal'], grant['delegate_agent_id'], grant.get('status','ACTIVE'),
                canonical_json(grant.get('allowed_actions',[])), canonical_json(grant.get('resource_prefixes',[])),
                canonical_decimal(max_amount), grant_currency, grant['expires_at'], canonical_json(grant.get('metadata',{})), ts, ts
            ))
        return self.get_delegation(grant['grant_id'], grant['tenant_id'])

    def get_delegation(self, grant_id: str, tenant_id: str | None = None) -> dict[str, Any]:
        q='SELECT * FROM delegation_grants WHERE grant_id=?'; args:list[Any]=[grant_id]
        if tenant_id is not None:
            q += ' AND tenant_id=?'; args.append(tenant_id)
        with self.conn() as c:
            r=c.execute(q,args).fetchone()
        if not r:
            raise KeyError(grant_id)
        return {
            'grant_id':r['grant_id'],'tenant_id':r['tenant_id'],'issuer_principal':r['issuer_principal'],
            'delegate_agent_id':r['delegate_agent_id'],'status':r['status'],
            'allowed_actions':json.loads(r['allowed_actions_json']),'resource_prefixes':json.loads(r['resource_prefixes_json']),
            'max_amount':r['max_amount'],'currency':r['currency'],'expires_at':r['expires_at'],
            'metadata':json.loads(r['metadata_json']),'created_at':r['created_at'],'updated_at':r['updated_at']
        }

    def revoke_delegation(self, grant_id: str, tenant_id: str) -> dict[str, Any]:
        ts=now()
        with self._lock, self.conn() as c:
            cur=c.execute('UPDATE delegation_grants SET status=?,updated_at=? WHERE grant_id=? AND tenant_id=?',
                          ('REVOKED',ts,grant_id,tenant_id))
            if cur.rowcount != 1:
                raise KeyError(grant_id)
        return self.get_delegation(grant_id, tenant_id)

    # ---- Side-effect ledger / Saga substrate --------------------------
    def reserve_effect(self, task_id: str, effect_key: str, effect_type: str, request: dict[str, Any], execution_context: dict[str, Any] | None = None) -> tuple[dict[str, Any], bool]:
        """Atomically reserve a side effect before calling an external system.

        The `(task_id, effect_key)` uniqueness boundary prevents duplicate PO/booking
        creation after retry or worker recovery.
        """
        req_hash = digest(request); ctx_hash = digest(execution_context) if execution_context is not None else None; ts = now()
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                old = c.execute('SELECT * FROM effects WHERE task_id=? AND effect_key=?', (task_id, effect_key)).fetchone()
                if old:
                    if not hmac.compare_digest(old['request_hash'], req_hash):
                        raise EffectConflict('same effect_key reused with different request')
                    old_ctx_hash = old['execution_context_hash']
                    if ctx_hash is not None and old_ctx_hash is not None and not hmac.compare_digest(old_ctx_hash, ctx_hash):
                        raise EffectConflict('same effect_key reused with different execution context')
                    if ctx_hash is not None and old_ctx_hash is None:
                        raise EffectConflict('existing effect has no execution context; refusing authority context upgrade on replay')
                    if ctx_hash is None and old_ctx_hash is not None:
                        raise EffectConflict('existing effect is authority-bound; refusing execution_context downgrade on replay')
                    c.execute('COMMIT')
                    return self._effect_row(old), True
                effect_id = f'effect-{uuid.uuid4().hex[:16]}'
                c.execute('''INSERT INTO effects(effect_id,task_id,effect_key,effect_type,status,request_hash,request_json,execution_context_json,execution_context_hash,created_at,updated_at)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                          (effect_id, task_id, effect_key, effect_type, 'RESERVED', req_hash, canonical_json(request),
                           canonical_json(execution_context) if execution_context is not None else None, ctx_hash, ts, ts))
                t = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()
                if not t:
                    raise KeyError(task_id)
                self._append_event(c, task_id, t['trace_id'], 'effect.reserved',
                                   {'effect_id': effect_id, 'effect_key': effect_key, 'effect_type': effect_type, 'request_hash': req_hash,
                                    'execution_context_hash': ctx_hash}, ts)
                row = c.execute('SELECT * FROM effects WHERE effect_id=?', (effect_id,)).fetchone()
                c.execute('COMMIT')
                return self._effect_row(row), False
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

    def complete_effect(self, task_id: str, effect_key: str, *, external_ref: str, result: dict[str, Any]) -> dict[str, Any]:
        ts = now()
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                r = c.execute('SELECT * FROM effects WHERE task_id=? AND effect_key=?', (task_id, effect_key)).fetchone()
                if not r:
                    raise KeyError(effect_key)
                if r['status'] == 'COMPLETED':
                    existing = self._effect_row(r)
                    if existing['external_ref'] == external_ref and existing['result'] == result:
                        c.execute('COMMIT'); return existing
                    raise EffectConflict('completed effect cannot be changed')
                if r['status'] != 'RESERVED':
                    raise EffectConflict(f"effect cannot complete from {r['status']}")
                c.execute('UPDATE effects SET status=?,external_ref=?,result_json=?,updated_at=? WHERE effect_id=?',
                          ('COMPLETED', external_ref, canonical_json(result), ts, r['effect_id']))
                trace = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()['trace_id']
                self._append_event(c, task_id, trace, 'effect.completed',
                                   {'effect_key': effect_key, 'effect_type': r['effect_type'], 'external_ref': external_ref}, ts)
                row = c.execute('SELECT * FROM effects WHERE effect_id=?', (r['effect_id'],)).fetchone()
                c.execute('COMMIT'); return self._effect_row(row)
            except Exception:
                if c.in_transaction: c.execute('ROLLBACK')
                raise

    def fail_effect(self, task_id: str, effect_key: str, error: dict[str, Any]) -> dict[str, Any]:
        ts = now()
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                r = c.execute('SELECT * FROM effects WHERE task_id=? AND effect_key=?', (task_id, effect_key)).fetchone()
                if not r: raise KeyError(effect_key)
                if r['status'] != 'RESERVED': raise EffectConflict(f"effect cannot fail from {r['status']}")
                c.execute('UPDATE effects SET status=?,result_json=?,updated_at=? WHERE effect_id=?',
                          ('FAILED', canonical_json({'error': error}), ts, r['effect_id']))
                trace = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()['trace_id']
                self._append_event(c, task_id, trace, 'effect.failed', {'effect_key': effect_key, 'error': error}, ts)
                row=c.execute('SELECT * FROM effects WHERE effect_id=?',(r['effect_id'],)).fetchone(); c.execute('COMMIT')
                return self._effect_row(row)
            except Exception:
                if c.in_transaction: c.execute('ROLLBACK')
                raise

    def compensate_effect(self, task_id: str, effect_key: str, compensation: dict[str, Any]) -> dict[str, Any]:
        ts = now()
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                r = c.execute('SELECT * FROM effects WHERE task_id=? AND effect_key=?', (task_id, effect_key)).fetchone()
                if not r: raise KeyError(effect_key)
                if r['status'] == 'COMPENSATED':
                    existing = self._effect_row(r)
                    if existing['compensation'] == compensation:
                        c.execute('COMMIT'); return existing
                    raise EffectConflict('compensation cannot be changed')
                if r['status'] != 'COMPLETED':
                    raise EffectConflict(f"only COMPLETED effects can be compensated, got {r['status']}")
                c.execute('UPDATE effects SET status=?,compensation_json=?,updated_at=? WHERE effect_id=?',
                          ('COMPENSATED', canonical_json(compensation), ts, r['effect_id']))
                trace = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()['trace_id']
                self._append_event(c, task_id, trace, 'effect.compensated',
                                   {'effect_key': effect_key, 'compensation': compensation}, ts)
                row=c.execute('SELECT * FROM effects WHERE effect_id=?',(r['effect_id'],)).fetchone(); c.execute('COMMIT')
                return self._effect_row(row)
            except Exception:
                if c.in_transaction: c.execute('ROLLBACK')
                raise

    def get_effect(self, task_id: str, effect_key: str) -> dict[str, Any]:
        with self.conn() as c:
            r=c.execute('SELECT * FROM effects WHERE task_id=? AND effect_key=?',(task_id,effect_key)).fetchone()
        if not r:
            raise KeyError(effect_key)
        return self._effect_row(r)

    def list_effects(self, task_id: str) -> list[dict[str, Any]]:
        with self.conn() as c:
            rows=c.execute('SELECT * FROM effects WHERE task_id=? ORDER BY created_at,effect_id',(task_id,)).fetchall()
        return [self._effect_row(r) for r in rows]

    def _effect_row(self, r: sqlite3.Row) -> dict[str, Any]:
        return {'effect_id':r['effect_id'],'task_id':r['task_id'],'effect_key':r['effect_key'],'effect_type':r['effect_type'],
                'status':r['status'],'request':json.loads(r['request_json']),
                'execution_context':json.loads(r['execution_context_json']) if r['execution_context_json'] else None,
                'execution_context_hash':r['execution_context_hash'],'external_ref':r['external_ref'],
                'result':json.loads(r['result_json']) if r['result_json'] else None,
                'compensation':json.loads(r['compensation_json']) if r['compensation_json'] else None,
                'created_at':r['created_at'],'updated_at':r['updated_at']}

    # ---- Manual exceptional-resolution state -----------------------------
    def _manual_intervention_row(self, r: sqlite3.Row) -> dict[str, Any]:
        return {
            'intervention_id': r['intervention_id'],
            'task_id': r['task_id'],
            'effect_key': r['effect_key'],
            'status': r['status'],
            'code': r['code'],
            'summary': r['summary'],
            'required_action': r['required_action'],
            'prohibited_automatic_action': r['prohibited_automatic_action'],
            'allowed_resolutions': json.loads(r['allowed_resolutions_json']),
            'known_facts': json.loads(r['known_facts_json']),
            'unknown_facts': json.loads(r['unknown_facts_json']),
            'evidence': json.loads(r['evidence_json']),
            'resolution': json.loads(r['resolution_json']) if r['resolution_json'] else None,
            'created_at': r['created_at'],
            'updated_at': r['updated_at'],
        }

    def open_manual_intervention(
        self,
        *,
        task_id: str,
        effect_key: str,
        code: str,
        summary: str,
        required_action: str,
        prohibited_automatic_action: str,
        allowed_resolutions: list[str],
        known_facts: dict[str, Any],
        unknown_facts: list[str],
        evidence: dict[str, Any],
    ) -> tuple[dict[str, Any], bool]:
        """Open one durable manual intervention per ambiguous effect.

        Repeated reconciliation is idempotent: it returns the already-open
        intervention rather than emitting a second independent operator task.
        """
        ts = now()
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                effect = c.execute(
                    'SELECT * FROM effects WHERE task_id=? AND effect_key=?', (task_id, effect_key)
                ).fetchone()
                if not effect:
                    raise KeyError(effect_key)
                if effect['status'] != 'RESERVED':
                    raise EffectConflict(
                        f"manual intervention requires RESERVED effect, got {effect['status']}"
                    )
                old = c.execute(
                    "SELECT * FROM manual_interventions WHERE task_id=? AND effect_key=? AND status='OPEN'",
                    (task_id, effect_key),
                ).fetchone()
                if old:
                    c.execute('COMMIT')
                    return self._manual_intervention_row(old), True
                intervention_id = f'manual-{uuid.uuid4().hex[:16]}'
                c.execute(
                    '''INSERT INTO manual_interventions(
                         intervention_id,task_id,effect_key,status,code,summary,required_action,
                         prohibited_automatic_action,allowed_resolutions_json,known_facts_json,
                         unknown_facts_json,evidence_json,created_at,updated_at
                       ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (
                        intervention_id, task_id, effect_key, 'OPEN', code, summary, required_action,
                        prohibited_automatic_action, canonical_json(allowed_resolutions),
                        canonical_json(known_facts), canonical_json(unknown_facts),
                        canonical_json(evidence), ts, ts,
                    ),
                )
                trace = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()
                if not trace:
                    raise KeyError(task_id)
                self._append_event(
                    c,
                    task_id,
                    trace['trace_id'],
                    'human.intervention_required',
                    {
                        'intervention_id': intervention_id,
                        'effect_key': effect_key,
                        'code': code,
                        'summary': summary,
                        'required_action': required_action,
                        'prohibited_automatic_action': prohibited_automatic_action,
                        'allowed_resolutions': allowed_resolutions,
                        'known_facts': known_facts,
                        'unknown_facts': unknown_facts,
                        'evidence': evidence,
                    },
                    ts,
                )
                row = c.execute(
                    'SELECT * FROM manual_interventions WHERE intervention_id=?', (intervention_id,)
                ).fetchone()
                c.execute('COMMIT')
                return self._manual_intervention_row(row), False
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

    def get_open_manual_intervention(self, task_id: str, effect_key: str) -> dict[str, Any] | None:
        with self.conn() as c:
            row = c.execute(
                "SELECT * FROM manual_interventions WHERE task_id=? AND effect_key=? AND status='OPEN'",
                (task_id, effect_key),
            ).fetchone()
        return self._manual_intervention_row(row) if row else None

    def list_manual_interventions(self, task_id: str) -> list[dict[str, Any]]:
        with self.conn() as c:
            rows = c.execute(
                'SELECT * FROM manual_interventions WHERE task_id=? ORDER BY created_at, intervention_id',
                (task_id,),
            ).fetchall()
        return [self._manual_intervention_row(r) for r in rows]

    def resolve_manual_intervention_effect(
        self,
        *,
        task_id: str,
        effect_key: str,
        intervention_id: str,
        resolution: str,
        detail: dict[str, Any],
        external_ref: str | None = None,
    ) -> dict[str, Any]:
        """Atomically resolve the operator state and the ambiguous Effect.

        ABORT_UNRESOLVED deliberately becomes UNRESOLVED rather than FAILED so
        the durable ledger never turns an unknown external outcome into a false
        known-no-effect assertion.
        """
        ts = now()
        with self._lock, self.conn() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                intervention = c.execute(
                    'SELECT * FROM manual_interventions WHERE intervention_id=? AND task_id=? AND effect_key=?',
                    (intervention_id, task_id, effect_key),
                ).fetchone()
                if not intervention or intervention['status'] != 'OPEN':
                    raise EffectConflict('manual intervention is not OPEN for this effect')
                allowed = set(json.loads(intervention['allowed_resolutions_json']))
                if resolution not in allowed:
                    raise EffectConflict(f'manual resolution {resolution} is not allowed for this intervention')
                effect = c.execute(
                    'SELECT * FROM effects WHERE task_id=? AND effect_key=?', (task_id, effect_key)
                ).fetchone()
                if not effect:
                    raise KeyError(effect_key)
                if effect['status'] != 'RESERVED':
                    raise EffectConflict(
                        f"manual resolution requires RESERVED effect, got {effect['status']}"
                    )

                if resolution == 'EXTERNAL_EFFECT_FOUND':
                    if not external_ref:
                        raise ValueError('external_ref is required when external effect is found')
                    c.execute(
                        'UPDATE effects SET status=?,external_ref=?,result_json=?,updated_at=? WHERE effect_id=?',
                        ('COMPLETED', external_ref, canonical_json({'manual_resolution': detail}), ts, effect['effect_id']),
                    )
                elif resolution == 'EXTERNAL_EFFECT_NOT_FOUND_ABORT':
                    c.execute(
                        'UPDATE effects SET status=?,result_json=?,updated_at=? WHERE effect_id=?',
                        (
                            'FAILED',
                            canonical_json({'error': {
                                'code': resolution,
                                'reason': 'trusted operator evidence confirms the external effect did not occur',
                                **detail,
                            }}),
                            ts,
                            effect['effect_id'],
                        ),
                    )
                elif resolution == 'ABORT_UNRESOLVED':
                    c.execute(
                        'UPDATE effects SET status=?,result_json=?,updated_at=? WHERE effect_id=?',
                        (
                            'UNRESOLVED',
                            canonical_json({'error': {
                                'code': resolution,
                                'reason': 'workflow stopped while external outcome remains unknown',
                                **detail,
                            }}),
                            ts,
                            effect['effect_id'],
                        ),
                    )
                else:
                    raise EffectConflict(f'unsupported manual resolution: {resolution}')

                c.execute(
                    'UPDATE manual_interventions SET status=?,resolution_json=?,updated_at=? WHERE intervention_id=?',
                    ('RESOLVED', canonical_json(detail), ts, intervention_id),
                )
                trace = c.execute('SELECT trace_id FROM tasks WHERE task_id=?', (task_id,)).fetchone()
                self._append_event(
                    c,
                    task_id,
                    trace['trace_id'],
                    'human.intervention_resolved',
                    {'intervention_id': intervention_id, 'effect_key': effect_key, **detail},
                    ts,
                )
                if resolution == 'ABORT_UNRESOLVED':
                    self._append_event(
                        c,
                        task_id,
                        trace['trace_id'],
                        'effect.unresolved',
                        {
                            'effect_key': effect_key,
                            'reason': 'manual workflow abort preserved unknown external outcome',
                            'intervention_id': intervention_id,
                        },
                        ts,
                    )
                row = c.execute('SELECT * FROM effects WHERE effect_id=?', (effect['effect_id'],)).fetchone()
                c.execute('COMMIT')
                return self._effect_row(row)
            except Exception:
                if c.in_transaction:
                    c.execute('ROLLBACK')
                raise

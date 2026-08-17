# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


def _parse_json_object(env_name: str) -> dict:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{env_name} must be a JSON object") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"{env_name} must be a JSON object")
    return data


def _parse_tenant_keys(default_tenant: str, legacy_key: str) -> dict[str, str]:
    data = _parse_json_object("A2EO_API_KEYS")
    if not data:
        return {default_tenant: legacy_key}
    out: dict[str, str] = {}
    for tenant, key in data.items():
        if not isinstance(tenant, str) or not tenant.strip() or not isinstance(key, str) or len(key) < 8:
            raise RuntimeError("Invalid tenant API-key mapping / 租户 API Key 映射无效")
        out[tenant.strip()] = key
    return out


@dataclass(frozen=True)
class Settings:
    api_key: str
    api_keys_by_tenant: dict[str, str]
    default_tenant: str
    admin_api_key: str
    tenant_policies: dict[str, dict]
    default_auto_approval_limit: float
    allowed_agent_hosts: tuple[str, ...]
    db_path: str
    poll_interval: float
    request_timeout: float
    retry_attempts: int
    retry_base_delay: float
    response_max_age_seconds: float
    worker_lease_seconds: float
    worker_heartbeat_seconds: float
    worker_max_attempts: int
    supplier_a_url: str
    supplier_b_url: str
    logistics_url: str
    policy_url: str


def get_settings() -> Settings:
    root = Path(__file__).resolve().parents[1]
    default_tenant = os.getenv("A2EO_DEFAULT_TENANT", "demo-tenant").strip() or "demo-tenant"
    api_key = os.getenv("A2EO_API_KEY", "dev-secret-change-me")
    hosts = tuple(
        h.strip().lower()
        for h in os.getenv("A2EO_ALLOWED_AGENT_HOSTS", "127.0.0.1,localhost,::1").split(",")
        if h.strip()
    )
    return Settings(
        api_key=api_key,
        api_keys_by_tenant=_parse_tenant_keys(default_tenant, api_key),
        default_tenant=default_tenant,
        admin_api_key=os.getenv("A2EO_ADMIN_API_KEY", "dev-admin-change-me"),
        tenant_policies=_parse_json_object("A2EO_TENANT_POLICIES"),
        default_auto_approval_limit=float(os.getenv("A2EO_DEFAULT_AUTO_APPROVAL_LIMIT", "5000")),
        allowed_agent_hosts=hosts,
        db_path=os.getenv("A2EO_DB_PATH", str(root / "runtime" / "a2eo_preview.db")),
        poll_interval=float(os.getenv("A2EO_POLL_INTERVAL", "0.25")),
        request_timeout=float(os.getenv("A2EO_REQUEST_TIMEOUT", "2.0")),
        retry_attempts=int(os.getenv("A2EO_RETRY_ATTEMPTS", "3")),
        retry_base_delay=float(os.getenv("A2EO_RETRY_BASE_DELAY", "0.1")),
        response_max_age_seconds=float(os.getenv("A2EO_RESPONSE_MAX_AGE_SECONDS", "300")),
        worker_lease_seconds=float(os.getenv("A2EO_WORKER_LEASE_SECONDS", "30")),
        worker_heartbeat_seconds=float(os.getenv("A2EO_WORKER_HEARTBEAT_SECONDS", "10")),
        worker_max_attempts=int(os.getenv("A2EO_WORKER_MAX_ATTEMPTS", "3")),
        supplier_a_url=os.getenv("SUPPLIER_A_URL", "http://127.0.0.1:8102/messages"),
        supplier_b_url=os.getenv("SUPPLIER_B_URL", "http://127.0.0.1:8103/messages"),
        logistics_url=os.getenv("LOGISTICS_URL", "http://127.0.0.1:8104/messages"),
        policy_url=os.getenv("POLICY_URL", "http://127.0.0.1:8105/messages"),
    )

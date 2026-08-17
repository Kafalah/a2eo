# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import hmac
from urllib.parse import urlparse

from fastapi import Header, HTTPException, status

from .config import get_settings


def _unauthorized(message: str = "Missing or invalid credentials / 凭证缺失或无效") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "UNAUTHORIZED", "message": message},
        headers={"WWW-Authenticate": "ApiKey"},
    )


def require_auth(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    x_tenant_id: str | None = Header(default=None, alias="X-Tenant-Id"),
) -> str:
    """Bind API key to a specific tenant; caller cannot choose another tenant header."""
    if not x_tenant_id or not x_tenant_id.strip():
        raise _unauthorized("X-Tenant-Id is required / 必须提供 X-Tenant-Id")
    tenant = x_tenant_id.strip()
    expected = get_settings().api_keys_by_tenant.get(tenant)
    if not expected or not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise _unauthorized()
    return tenant


def require_admin(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")) -> str:
    expected = get_settings().admin_api_key
    if not x_admin_key or not hmac.compare_digest(x_admin_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "ADMIN_UNAUTHORIZED", "message": "Admin credential required / 需要管理员凭证"},
            headers={"WWW-Authenticate": "ApiKey"},
        )
    return "admin"


def validate_agent_endpoint(endpoint: str) -> str:
    """Basic SSRF boundary for the preview registry: explicit host allowlist only."""
    s = get_settings()
    try:
        u = urlparse(endpoint)
    except Exception as exc:
        raise HTTPException(status_code=400, detail={"code": "INVALID_AGENT_ENDPOINT"}) from exc
    if u.scheme not in {"http", "https"} or not u.hostname:
        raise HTTPException(status_code=400, detail={"code": "INVALID_AGENT_ENDPOINT", "message": "Only http/https endpoints are allowed"})
    if u.username or u.password or u.fragment:
        raise HTTPException(status_code=400, detail={"code": "UNSAFE_AGENT_ENDPOINT"})
    if u.hostname.lower() not in set(s.allowed_agent_hosts):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "AGENT_HOST_NOT_ALLOWED",
                "host": u.hostname,
                "message": "Host must be explicitly allowlisted via A2EO_ALLOWED_AGENT_HOSTS / 主机必须显式加入白名单",
            },
        )
    return endpoint

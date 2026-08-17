# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from typing import Any

# Worker lease/fencing internals are deliberately excluded from tenant/protocol-facing views.
_INTERNAL_TASK_FIELDS = {
    "worker_id",
    "lease_token",
    "lease_expires_at",
    "heartbeat_at",
}


def public_task(task: dict[str, Any]) -> dict[str, Any]:
    """Return a tenant-safe task representation.

    Lease ownership and fencing tokens are execution-control secrets/implementation
    details. Exposing them provides no client value and unnecessarily widens the
    attack/debug surface.
    """
    return {k: v for k, v in task.items() if k not in _INTERNAL_TASK_FIELDS}

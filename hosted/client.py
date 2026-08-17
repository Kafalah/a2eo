# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
from typing import Any
import httpx


class RemoteCallError(RuntimeError):
    def __init__(self, code: str, endpoint: str, detail: str):
        super().__init__(f"{code}: {endpoint}: {detail}")
        self.code=code; self.endpoint=endpoint; self.detail=detail


async def post_json_retry(endpoint: str, body: dict[str, Any], *, timeout: float, attempts: int, base_delay: float) -> dict[str, Any]:
    last: Exception | None = None
    for i in range(max(1, attempts)):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                r=await client.post(endpoint,json=body)
                r.raise_for_status()
                data=r.json()
                if not isinstance(data,dict): raise ValueError("response is not JSON object")
                return data
        except Exception as exc:
            last=exc
            if i+1 < max(1,attempts): await asyncio.sleep(base_delay*(2**i))
    raise RemoteCallError("REMOTE_CALL_FAILED",endpoint,repr(last))

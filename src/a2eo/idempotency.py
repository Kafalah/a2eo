# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from typing import Any, Callable


class IdempotencyStore:
    def __init__(self) -> None:
        self._results: dict[str, Any] = {}

    def execute_once(self, key: str, fn: Callable[[], Any]) -> tuple[Any, bool]:
        if key in self._results:
            return self._results[key], True
        result = fn()
        self._results[key] = result
        return result, False

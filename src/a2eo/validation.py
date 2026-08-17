# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


class SchemaValidationError(ValueError):
    pass


class SchemaRegistry:
    """Load schemas either from an explicit source-tree directory or packaged resources."""

    def __init__(self, schema_dir: Path | None = None) -> None:
        self.schema_dir = schema_dir
        self.validators: dict[str, Draft202012Validator] = {}

    def _read_schema(self, name: str) -> str:
        if self.schema_dir is not None:
            return (self.schema_dir / name).read_text(encoding="utf-8")
        try:
            return resources.files("a2eo.schemas").joinpath(name).read_text(encoding="utf-8")
        except ModuleNotFoundError:
            # Source-tree execution imports this package as ``src.a2eo`` in
            # the conformance tests. Keep the repository root schemas as the
            # source-of-truth fallback; installed wheels use package resources.
            source_schema = Path(__file__).resolve().parents[2] / "schemas" / name
            if source_schema.is_file():
                return source_schema.read_text(encoding="utf-8")
            raise

    def _validator(self, name: str) -> Draft202012Validator:
        if name not in self.validators:
            schema = json.loads(self._read_schema(name))
            self.validators[name] = Draft202012Validator(schema, format_checker=FormatChecker())
        return self.validators[name]

    def validate(self, name: str, instance: dict[str, Any]) -> None:
        errors = sorted(self._validator(name).iter_errors(instance), key=lambda e: list(e.path))
        if errors:
            e = errors[0]
            path = ".".join(str(p) for p in e.path) or "$"
            raise SchemaValidationError(f"{name} validation failed at {path}: {e.message}")

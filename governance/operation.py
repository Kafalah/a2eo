# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import math
import re
from typing import Any, Mapping


_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


class CanonicalOperationError(ValueError):
    """The enterprise operation cannot be represented safely and deterministically."""


def _required_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CanonicalOperationError(f"{name} must be a non-empty string")
    return value.strip()


def normalize_currency(value: Any, *, required: bool) -> str | None:
    if value is None:
        if required:
            raise CanonicalOperationError("currency is required when amount is present")
        return None
    if not isinstance(value, str):
        raise CanonicalOperationError("currency must be a three-letter uppercase code")
    currency = value.strip().upper()
    if not _CURRENCY_RE.fullmatch(currency):
        raise CanonicalOperationError("currency must match ^[A-Z]{3}$")
    return currency


def normalize_amount(value: Any, *, required: bool = False) -> Decimal | None:
    if value is None:
        if required:
            raise CanonicalOperationError("amount is required")
        return None
    if isinstance(value, bool):
        raise CanonicalOperationError("amount must be a finite non-negative decimal value")
    if isinstance(value, float) and not math.isfinite(value):
        raise CanonicalOperationError("amount must be finite")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise CanonicalOperationError("amount must be a finite non-negative decimal value") from exc
    if not amount.is_finite():
        raise CanonicalOperationError("amount must be finite")
    if amount < 0:
        raise CanonicalOperationError("amount must be non-negative")
    return amount


def canonical_decimal(value: Decimal | None) -> str | None:
    if value is None:
        return None
    # Decimal('0E-10') and Decimal('-0') are represented identically.
    if value == 0:
        return "0"
    text = format(value.normalize(), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _validate_json_value(value: Any, path: str = "payload") -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CanonicalOperationError(f"{path} contains non-finite float")
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            _validate_json_value(item, f"{path}[{i}]")
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise CanonicalOperationError(f"{path} contains a non-string object key")
            _validate_json_value(item, f"{path}.{key}")
        return
    raise CanonicalOperationError(f"{path} contains non-JSON value of type {type(value).__name__}")


def _canonical_json(value: Mapping[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class CanonicalOperation:
    """One immutable authorization + Effect payload unit.

    The exact payload sent to the Connector is embedded in this document. Policy
    dimensions (tenant/action/resource/money) and the mutation payload therefore
    share one canonical hash and cannot drift between authorization and execution.
    """

    task_id: str
    tenant_id: str
    action: str
    resource_id: str
    amount: str | None
    currency: str | None
    payload: dict[str, Any]

    @classmethod
    def build(
        cls,
        store: Any,
        *,
        task_id: str,
        tenant_id: str,
        action: str,
        resource_id: str,
        payload: dict[str, Any],
        amount: Any = None,
        currency: Any = None,
    ) -> "CanonicalOperation":
        task_id = _required_text(task_id, "task_id")
        tenant_id = _required_text(tenant_id, "tenant_id")
        action = _required_text(action, "action")
        resource_id = _required_text(resource_id, "resource_id")
        if not isinstance(payload, dict) or not payload:
            raise CanonicalOperationError("payload must be a non-empty JSON object")
        _validate_json_value(payload)

        task = store.get_task(task_id)
        task_tenant = task.get("tenant_id")
        if task_tenant != tenant_id:
            raise CanonicalOperationError(
                f"TASK_TENANT_MISMATCH: task tenant {task_tenant!r} != authority tenant {tenant_id!r}"
            )

        amount_dec = normalize_amount(amount)
        currency_norm = normalize_currency(currency, required=amount_dec is not None)
        if amount_dec is None and currency_norm is not None:
            raise CanonicalOperationError("currency cannot be supplied without amount")

        # If the actual connector payload itself declares top-level monetary fields,
        # they must agree with the policy dimensions. We do not inject fields into a
        # vendor payload because that could alter the ERP request contract.
        if "amount" in payload:
            payload_amount = normalize_amount(payload.get("amount"), required=True)
            if amount_dec is None or payload_amount != amount_dec:
                raise CanonicalOperationError("payload.amount does not match authorized operation amount")
        if "currency" in payload:
            payload_currency = normalize_currency(payload.get("currency"), required=True)
            if currency_norm is None or payload_currency != currency_norm:
                raise CanonicalOperationError("payload.currency does not match authorized operation currency")

        # Round-trip through strict canonical JSON to copy the payload and prove it
        # has no NaN/Infinity or implementation-specific Python object values.
        payload_copy = json.loads(_canonical_json(payload))
        return cls(
            task_id=task_id,
            tenant_id=tenant_id,
            action=action,
            resource_id=resource_id,
            amount=canonical_decimal(amount_dec),
            currency=currency_norm,
            payload=payload_copy,
        )

    def document(self) -> dict[str, Any]:
        return {
            "schema": "a2eo.canonical-operation.v0.4.5",
            "task_id": self.task_id,
            "tenant_id": self.tenant_id,
            "action": self.action,
            "resource_id": self.resource_id,
            "money": {"amount": self.amount, "currency": self.currency},
            "payload": self.payload,
        }

    def digest(self) -> str:
        return sha256(_canonical_json(self.document()).encode("utf-8")).hexdigest()

    def policy_amount(self) -> Decimal | None:
        return Decimal(self.amount) if self.amount is not None else None

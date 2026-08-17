# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from .utils import utcnow, iso, uid, parse_iso
from .idempotency import IdempotencyStore
from .security import IdentityRegistry


@dataclass(frozen=True)
class SupplierConfig:
    supplier_id: str
    agent_id: str
    org_id: str
    unit_price: float
    stock: int
    prep_hours: float
    approved: bool = True
    quote_valid_minutes: int = 60
    reject_po: bool = False
    acknowledgment_required: bool = True


@dataclass(frozen=True)
class TransportConfig:
    supplier_id: str
    transit_hours: float
    cost: float
    currency: str = "CNY"


class InventoryService:
    def __init__(self, stock: dict[str, int]) -> None:
        self.stock = stock

    def query(self, part_number: str) -> int:
        return int(self.stock.get(part_number, 0))


class ProcurementSystem:
    def __init__(self, idem: IdempotencyStore) -> None:
        self.idem = idem
        self.prs: dict[str, dict[str, Any]] = {}
        self.pos: dict[str, dict[str, Any]] = {}

    def create_pr(self, requirement: dict[str, Any]) -> dict[str, Any]:
        pr_id = uid("PR")
        pr = {"pr_id": pr_id, "requirement_id": requirement["requirement_id"], "status": "APPROVED"}
        self.prs[pr_id] = pr
        return pr

    def create_po(self, *, supplier_id: str, part_number: str, quantity: int,
                  unit_price: float, currency: str, idempotency_key: str) -> tuple[dict[str, Any], bool]:
        def create() -> dict[str, Any]:
            po_id = uid("PO")
            po = {
                "po_id": po_id,
                "supplier_id": supplier_id,
                "part_number": part_number,
                "quantity": quantity,
                "unit_price": unit_price,
                "currency": currency,
                "idempotency_key": idempotency_key,
                "status": "CREATED",
            }
            self.pos[po_id] = po
            return po
        return self.idem.execute_once(idempotency_key, create)


class SupplierAgent:
    def __init__(self, cfg: SupplierConfig, registry: IdentityRegistry) -> None:
        self.cfg = cfg
        self.registry = registry

    def quote(self, rfq: dict[str, Any], *, now=None) -> dict[str, Any]:
        now = now or utcnow()
        self.registry.authorize(self.cfg.org_id, self.cfg.agent_id, "quote.submit")
        return {
            "quote_id": uid("Q"),
            "rfq_id": rfq["rfq_id"],
            "supplier_id": self.cfg.supplier_id,
            "supplier_agent_id": self.cfg.agent_id,
            "supplier_org_id": self.cfg.org_id,
            "part_number": rfq["part_number"],
            "offered_quantity": min(rfq["quantity"], self.cfg.stock),
            "unit_price": self.cfg.unit_price,
            "currency": "CNY",
            "available_quantity": self.cfg.stock,
            "prep_hours": self.cfg.prep_hours,
            "quote_valid_until": iso(now + timedelta(minutes=self.cfg.quote_valid_minutes)),
            "approved_supplier": self.cfg.approved,
        }

    def acknowledge_po(self, po: dict[str, Any]) -> dict[str, Any]:
        if not self.cfg.acknowledgment_required:
            return {"required": False, "status": "NOT_REQUIRED"}
        if self.cfg.reject_po:
            return {"required": True, "status": "REJECTED", "reason": "SUPPLIER_REJECTED"}
        if po["quantity"] > self.cfg.stock:
            return {"required": True, "status": "CHANGE_REQUESTED", "available_quantity": self.cfg.stock}
        return {"required": True, "status": "ACCEPTED"}


class LogisticsAgent:
    def __init__(self, configs: list[TransportConfig]) -> None:
        self.configs = {c.supplier_id: c for c in configs}

    def option(self, supplier_id: str, destination_id: str) -> dict[str, Any] | None:
        cfg = self.configs.get(supplier_id)
        if not cfg:
            return None
        return {
            "option_id": uid("TRNOPT"),
            "supplier_id": supplier_id,
            "destination_id": destination_id,
            "transit_hours": cfg.transit_hours,
            "cost": cfg.cost,
            "currency": cfg.currency,
        }

    def book(self, option: dict[str, Any]) -> dict[str, Any]:
        return {"booking_id": uid("BOOK"), "option_id": option["option_id"], "status": "BOOKED"}


class WarehouseService:
    def receive(self, po: dict[str, Any], received_quantity: int, *, include_asn: bool = True) -> dict[str, Any]:
        return {
            "receipt_id": uid("GR"),
            "po_id": po["po_id"],
            "received_quantity": received_quantity,
            "unit": "EA",
            "received_at": iso(utcnow()),
            "condition": "ACCEPTED",
            "asn_present": include_asn,
        }

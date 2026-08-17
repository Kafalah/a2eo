# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from datetime import timedelta
from .audit import AuditLog
from .idempotency import IdempotencyStore
from .orchestrator import UC001Orchestrator
from .policy import PolicyEngine
from .security import IdentityRegistry
from .services import InventoryService, ProcurementSystem, SupplierAgent, SupplierConfig, LogisticsAgent, TransportConfig, WarehouseService
from .utils import utcnow
from .validation import SchemaRegistry
from .message_bus import LocalMessageBus
from pathlib import Path


def build_demo(*, auto_limit: float = 5000.0, reject_a: bool = False,
               supplier_a_valid_minutes: int = 60,
               supplier_b_valid_minutes: int = 60,
               ack_required: bool = True,
               supplier_a_approved: bool = True,
               register_a: bool = True) -> tuple[UC001Orchestrator, dict]:
    registry = IdentityRegistry()
    if register_a:
        registry.register("supplier-a-org", "supplier-a-agent", {"quote.submit"})
    registry.register("supplier-b-org", "supplier-b-agent", {"quote.submit"})

    suppliers = [
        SupplierAgent(SupplierConfig(
            "supplier-a", "supplier-a-agent", "supplier-a-org",
            unit_price=320, stock=10, prep_hours=1,
            approved=supplier_a_approved, quote_valid_minutes=supplier_a_valid_minutes,
            reject_po=reject_a, acknowledgment_required=ack_required,
        ), registry),
        SupplierAgent(SupplierConfig(
            "supplier-b", "supplier-b-agent", "supplier-b-org",
            unit_price=280, stock=20, prep_hours=8,
            approved=True, quote_valid_minutes=supplier_b_valid_minutes,
            acknowledgment_required=ack_required,
        ), registry),
    ]
    logistics = LogisticsAgent([
        TransportConfig("supplier-a", transit_hours=5, cost=400),
        TransportConfig("supplier-b", transit_hours=14, cost=200),
    ])
    idem = IdempotencyStore()
    procurement = ProcurementSystem(idem)
    audit = AuditLog()
    schemas = SchemaRegistry()
    bus = LocalMessageBus(schemas, audit)
    orch = UC001Orchestrator(
        inventory=InventoryService({"6205-2RS": 0}),
        procurement=procurement,
        suppliers=suppliers,
        logistics=logistics,
        warehouse=WarehouseService(),
        policy=PolicyEngine(auto_approval_limit=auto_limit),
        audit=audit, schemas=schemas, bus=bus,
    )
    return orch, {"registry": registry, "idem": idem, "procurement": procurement, "audit": audit, "suppliers": suppliers, "schemas": schemas, "bus": bus}

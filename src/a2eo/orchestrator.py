# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from .audit import AuditLog
from .policy import PolicyEngine, PolicyDecision
from .services import InventoryService, ProcurementSystem, SupplierAgent, LogisticsAgent, WarehouseService
from .utils import utcnow, iso, uid
from .validation import SchemaRegistry
from .message_bus import LocalMessageBus


@dataclass
class RunResult:
    status: str
    reason: str
    selected_supplier: str | None
    po_id: str | None
    receipt_id: str | None
    audit_valid: bool
    details: dict[str, Any]


class UC001Orchestrator:
    def __init__(self, *, inventory: InventoryService, procurement: ProcurementSystem,
                 suppliers: list[SupplierAgent], logistics: LogisticsAgent,
                 warehouse: WarehouseService, policy: PolicyEngine, audit: AuditLog,
                 schemas: SchemaRegistry, bus: LocalMessageBus) -> None:
        self.inventory = inventory
        self.procurement = procurement
        self.suppliers = suppliers
        self.logistics = logistics
        self.warehouse = warehouse
        self.policy = policy
        self.audit = audit
        self.schemas = schemas
        self.bus = bus

    def _audit(self, event: str, data: dict[str, Any]) -> None:
        self.audit.append(event, data)

    def run(self, *, quantity: int = 2, deadline_hours: float = 8,
            human_approval: str = "APPROVE", received_quantity: int | None = None,
            include_asn: bool = True, now=None) -> RunResult:
        now = now or utcnow()
        requirement = {
            "requirement_id": uid("REQ"),
            "plant_id": "plant-a",
            "equipment_id": "PUMP-07",
            "part_number": "6205-2RS",
            "quantity": quantity,
            "unit": "EA",
            "created_at": iso(now),
            "required_delivery_at": iso(now + timedelta(hours=deadline_hours)),
            "reason": "predicted-bearing-failure",
        }
        self.schemas.validate("material-requirement.schema.json", requirement)
        trace_id = f"trace:{requirement['requirement_id']}"
        self.bus.send(kind="event", msg_type="material_requirement.created", sender={"agent_id":"maintenance-system","organization_id":"plant-a"}, receiver={"agent_id":"factory-agent","organization_id":"plant-a"}, payload=requirement, trace_id=trace_id, correlation_id=requirement["requirement_id"])
        self._audit("material_requirement.created", requirement)

        available = self.inventory.query(requirement["part_number"])
        self._audit("inventory.checked", {"available": available, "required": quantity})
        if available >= quantity:
            self._audit("inventory.reserved", {"quantity": quantity})
            return RunResult("CLOSED", "FULFILLED_FROM_INTERNAL_STOCK", None, None, None, self.audit.verify(), {"requirement": requirement})

        pr = self.procurement.create_pr(requirement)
        self._audit("purchase_requisition.created", pr)

        rfq = {
            "rfq_id": uid("RFQ"),
            "part_number": requirement["part_number"],
            "quantity": quantity,
            "unit": "EA",
            "ship_to": requirement["plant_id"],
            "required_delivery_at": requirement["required_delivery_at"],
        }
        self.schemas.validate("rfq.schema.json", rfq)
        self._audit("rfq.created", rfq)

        candidates: list[tuple[SupplierAgent, dict, dict, PolicyDecision]] = []
        denials: list[dict] = []
        for supplier in self.suppliers:
            try:
                self.bus.send(kind="command", msg_type="rfq.request", sender={"agent_id":"factory-agent","organization_id":"plant-a"}, receiver={"agent_id":supplier.cfg.agent_id,"organization_id":supplier.cfg.org_id}, payload=rfq, trace_id=trace_id, correlation_id=rfq["rfq_id"])
                quote = supplier.quote(rfq, now=now)
                self.schemas.validate("quote.schema.json", {k: quote[k] for k in ["quote_id","rfq_id","supplier_id","part_number","offered_quantity","unit_price","currency","available_quantity","prep_hours","quote_valid_until"]})
                self.bus.send(kind="response", msg_type="rfq.quote", sender={"agent_id":supplier.cfg.agent_id,"organization_id":supplier.cfg.org_id}, receiver={"agent_id":"factory-agent","organization_id":"plant-a"}, payload=quote, trace_id=trace_id, correlation_id=rfq["rfq_id"])
            except Exception as exc:
                self._audit("quote.rejected_security", {"error": str(exc), "supplier": supplier.cfg.supplier_id})
                continue
            self._audit("quote.received", quote)
            transport = self.logistics.option(quote["supplier_id"], requirement["plant_id"])
            if not transport:
                denials.append({"supplier": quote["supplier_id"], "reason": "NO_TRANSPORT_OPTION"})
                continue
            self.schemas.validate("transport-option.schema.json", transport)
            self.bus.send(kind="response", msg_type="transport_option.submit", sender={"agent_id":"logistics-agent","organization_id":"logistics-demo"}, receiver={"agent_id":"factory-agent","organization_id":"plant-a"}, payload=transport, trace_id=trace_id, correlation_id=quote["quote_id"])
            self._audit("transport_option.received", transport)
            decision = self.policy.evaluate(requirement=requirement, quote=quote, transport=transport, now=now)
            self._audit("policy.decision", {"supplier": quote["supplier_id"], **decision.to_dict()})
            if decision.status in {"ALLOW", "HUMAN_APPROVAL"}:
                candidates.append((supplier, quote, transport, decision))
            else:
                denials.append({"supplier": quote["supplier_id"], "reason": decision.reason_code})

        if not candidates:
            self._audit("procurement.failed", {"reason": "NO_FEASIBLE_PLAN", "denials": denials})
            return RunResult("FAILED", "NO_FEASIBLE_PLAN", None, None, None, self.audit.verify(), {"denials": denials})

        # Deterministic objective: cheapest feasible total cost, then fastest.
        candidates.sort(key=lambda item: (item[3].total_cost or 10**18, item[3].estimated_total_hours or 10**18))
        supplier, quote, transport, decision = candidates[0]
        self.bus.send(kind="decision", msg_type="supplier.awarded", sender={"agent_id":"policy-engine","organization_id":"plant-a"}, receiver={"agent_id":"factory-agent","organization_id":"plant-a"}, payload={"supplier_id": quote["supplier_id"], "quote_id": quote["quote_id"], "decision": decision.to_dict()}, trace_id=trace_id, correlation_id=pr["pr_id"])
        self._audit("supplier.awarded", {"supplier_id": quote["supplier_id"], "quote_id": quote["quote_id"]})

        if decision.status == "HUMAN_APPROVAL":
            self._audit("approval.requested", {"supplier_id": quote["supplier_id"], "total_cost": decision.total_cost})
            if human_approval != "APPROVE":
                self._audit("approval.rejected", {"supplier_id": quote["supplier_id"]})
                return RunResult("FAILED", "HUMAN_REJECTED", quote["supplier_id"], None, None, self.audit.verify(), {})
            self._audit("approval.granted", {"supplier_id": quote["supplier_id"]})

        idem_key = f"po:{requirement['requirement_id']}:{quote['supplier_id']}"
        po, replayed = self.procurement.create_po(
            supplier_id=quote["supplier_id"],
            part_number=requirement["part_number"],
            quantity=quantity,
            unit_price=quote["unit_price"],
            currency=quote["currency"],
            idempotency_key=idem_key,
        )
        self.schemas.validate("purchase-order.schema.json", {k: po[k] for k in ["po_id","supplier_id","part_number","quantity","unit_price","currency","idempotency_key"]})
        self.bus.send(kind="command", msg_type="purchase_order.create", sender={"agent_id":"factory-agent","organization_id":"plant-a"}, receiver={"agent_id":"procurement-system","organization_id":"plant-a"}, payload=po, trace_id=trace_id, correlation_id=pr["pr_id"], idempotency_key=idem_key)
        self._audit("purchase_order.created", {**po, "idempotent_replay": replayed})

        ack = supplier.acknowledge_po(po)
        self.bus.send(kind="response", msg_type="purchase_order.acknowledgment", sender={"agent_id":supplier.cfg.agent_id,"organization_id":supplier.cfg.org_id}, receiver={"agent_id":"factory-agent","organization_id":"plant-a"}, payload=ack, trace_id=trace_id, correlation_id=po["po_id"])
        self._audit("purchase_order.acknowledgment", ack)
        if ack["status"] == "REJECTED":
            return RunResult("FAILED", "SUPPLIER_REJECTED", quote["supplier_id"], po["po_id"], None, self.audit.verify(), {"ack": ack})
        if ack["status"] == "CHANGE_REQUESTED":
            return RunResult("FAILED", "SUPPLIER_CHANGE_REQUIRES_REEVALUATION", quote["supplier_id"], po["po_id"], None, self.audit.verify(), {"ack": ack})

        self.bus.send(kind="command", msg_type="transport_booking.request", sender={"agent_id":"factory-agent","organization_id":"plant-a"}, receiver={"agent_id":"logistics-agent","organization_id":"logistics-demo"}, payload=transport, trace_id=trace_id, correlation_id=po["po_id"], idempotency_key=f"book:{po['po_id']}")
        booking = self.logistics.book(transport)
        self._audit("transport.booked", booking)
        if include_asn:
            notice={"po_id": po["po_id"], "booking_id": booking["booking_id"]}
            self.bus.send(kind="event", msg_type="shipment.notice", sender={"agent_id":supplier.cfg.agent_id,"organization_id":supplier.cfg.org_id}, receiver={"agent_id":"factory-agent","organization_id":"plant-a"}, payload=notice, trace_id=trace_id, correlation_id=po["po_id"])
            self._audit("shipment.notice", notice)

        received_quantity = quantity if received_quantity is None else received_quantity
        receipt = self.warehouse.receive(po, received_quantity, include_asn=include_asn)
        self.schemas.validate("goods-receipt.schema.json", {k: receipt[k] for k in ["receipt_id","po_id","received_quantity","unit","received_at","condition"]})
        self.bus.send(kind="event", msg_type="goods_receipt.recorded", sender={"agent_id":"warehouse-system","organization_id":"plant-a"}, receiver={"agent_id":"factory-agent","organization_id":"plant-a"}, payload=receipt, trace_id=trace_id, correlation_id=po["po_id"])
        self._audit("goods_receipt.recorded", receipt)
        if received_quantity < quantity:
            self._audit("fulfillment.partial", {"required": quantity, "received": received_quantity})
            return RunResult("OPEN", "PARTIAL_RECEIPT", quote["supplier_id"], po["po_id"], receipt["receipt_id"], self.audit.verify(), {"receipt": receipt})

        self._audit("inventory.updated", {"part_number": requirement["part_number"], "quantity": received_quantity})
        self._audit("fulfillment.closed", {"requirement_id": requirement["requirement_id"], "po_id": po["po_id"]})
        return RunResult(
            "CLOSED", "SUCCESS", quote["supplier_id"], po["po_id"], receipt["receipt_id"],
            self.audit.verify(),
            {"requirement": requirement, "pr": pr, "quote": quote, "transport": transport, "decision": decision.to_dict(), "ack": ack, "receipt": receipt},
        )

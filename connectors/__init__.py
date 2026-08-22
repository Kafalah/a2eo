# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
"""Connector contracts for deterministic ERP/WMS/TMS/MES adapters."""
from .contracts import ConnectorOutcome, ConnectorResult, ReconciliationResult
from .erpnext import ERPNextPurchaseOrderConnector
from .odoo import OdooPurchaseOrderConnector

__all__ = [
    "ConnectorOutcome",
    "ConnectorResult",
    "ReconciliationResult",
    "ERPNextPurchaseOrderConnector",
    "OdooPurchaseOrderConnector",
]

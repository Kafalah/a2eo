# Reconciliation & Saga / 对账与补偿

## 1. The crash window / 崩溃窗口

```text
Local Effect = RESERVED
        |
        v
ERP creates Purchase Order
        |
        v
response is lost / worker crashes
        |
        v
local COMPLETED write never happens
```

On recovery, the system must not assume the PO was not created.

## 2. Reconciliation outcomes / 对账结果

`reliability/reconciliation.py` and the Connector runtime distinguish external evidence:

- **FOUND** -> confirm the local Effect from authoritative external evidence;
- **NOT_FOUND with strong no-effect proof** -> retry may be allowed only if the current operation contract permits it;
- **weak NOT_FOUND / UNKNOWN** -> keep uncertainty; do not manufacture failure;
- **insufficient recovery capability** -> durable manual review.

This is why `RESERVED` means external outcome unknown.

## 3. Saga is not rollback / Saga 不是数据库回滚

A business workflow may compensate completed effects in reverse business order, but the physical/business world may not return to its exact previous state. A cancellation request can itself timeout after commit, be asynchronous, be partially applicable, or require manual business repair.

A2EO therefore models compensation as a first-class Effect rather than marking the source operation magically undone.

Read: `reliability/connector_runtime.py`, `conformance/compensation-manual-invariants-v0.4.2-alpha.md`, and manual 12.

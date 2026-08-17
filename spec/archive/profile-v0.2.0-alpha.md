# A2EO Core Profile v0.2.0-alpha

**A2EO Industrial & Logistics Profile / A2EO 工业与物流领域 Profile**

Status: experimental protocol alpha; not an industry standard; no real procurement/payment/production control.

## 1. Scope / 范围

Reference use case: emergency industrial spare-part procurement + logistics coordination. The Core defines domain semantics and safety invariants; A2A/MCP/AIP are bindings, not the domain model itself.

## 2. Canonical domain objects / 核心对象

`MaterialRequirement`, `RFQ`, `Quote`, `PurchaseOrder`, `TransportOption`, `Approval`, `Shipment/GoodsReceipt`, `Evidence`, `Task`, `EffectRecord`.

Existing schemas under `schemas/` remain the machine-readable alpha contract. New reliability schemas are `task-reliability.schema.json` and `effect-record.schema.json`.

## 3. Task state / 任务状态

```text
SUBMITTED → WORKING → COMPLETED
                    ↘ INPUT_REQUIRED → COMPLETED / REJECTED / CANCELED
                    ↘ FAILED
SUBMITTED → CANCELED
```

Business outcome and platform state are separate: `NO_FEASIBLE_PLAN` can be a successfully completed decision task rather than a platform failure.

## 4. Security invariants / 安全不变量

v0.1 security invariants remain normative. This version additionally incorporates `conformance/reliability-invariants-v0.2.0-alpha.md`.

Critical rules:

- side-effecting commands MUST be idempotent at the business boundary;
- authorization MUST be checked independently of whether an Agent is technically capable of an action;
- stale/expired quotes and deadlines MUST be revalidated before approval/execution;
- policy/security dependency failure MUST fail closed;
- remote identities, trace/correlation fields, response type and freshness MUST be validated;
- internal worker fencing data MUST NOT be exposed through public protocol views.

## 5. Execution reliability / 执行可靠性

A Worker uses Lease + Heartbeat + Fencing Token. A reclaimed task advances the token. Old workers cannot commit and must stop participating after lease loss.

External side effects use an Effect Ledger. `RESERVED` is not proof of “not executed”; it represents an ambiguous remote outcome until a result is proven. Automatic replay of an ambiguous side effect is forbidden unless downstream deduplication with the same stable effect key is proven.

Compensation is an explicit Saga action and can fail independently.

## 6. Bindings / 绑定

- `bindings/a2a/`: executable A2A v1 semantic/HTTP+JSON alpha adapter; not certified/full conformance.
- `bindings/mcp/`: executable MCP 2026-07-28 tool-binding subset with discovery/list/call and strict transport header checks.
- `bindings/aip/`: semantic mapping only until exact official AIP wire structures are validated.

See `docs/compatibility-matrix-zh-en.md`.

## 7. Conformance philosophy / 符合性原则

Every normative `MUST` should have a focused test. Demo behavior is not a normative requirement unless a Core invariant explicitly says so.

Release-gate suites are isolated into separate Python processes to reduce cross-suite process/network contamination.

## 8. Explicit non-goals for this alpha / 本版明确不做

No real payment; no direct PLC/robot control; no real ERP/TMS side-effect connector; no production IAM/KMS/HA; no AIP conformance claim; no A2A/MCP certification claim.

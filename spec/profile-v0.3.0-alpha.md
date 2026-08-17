# A2EO Core Profile v0.3.0-alpha

**A2EO Industrial & Logistics Profile / A2EO 工业与物流领域 Profile**

Status: experimental vertical profile alpha. It is not an industry standard, not production software, and does not authorize real purchasing/payment/production control by itself.

## 1. Scope / 范围

Reference use case remains emergency industrial spare-part procurement + logistics coordination. v0.3 adds cross-enterprise **Delegation**, deterministic **Connector Contracts**, and **Reconciliation** for uncertain external side effects.

The Core defines **WHAT must be semantically/safely true**. AIP/A2A/MCP bindings and ERP/WMS/TMS adapters define HOW those requirements are carried or executed.

## 2. Canonical objects / 核心对象

`MaterialRequirement`, `RFQ`, `Quote`, `PurchaseOrder`, `TransportOption`, `Approval`, `Shipment`, `GoodsReceipt`, `Evidence`, `Task`, `EffectRecord`, `DelegationGrant`, `ConnectorContract`.

## 3. Separation of trust / 信任边界

```text
Agent message
  └─ business intent + delegation_ref
                 ↓
Trusted identity/delegation resolver
                 ↓
Policy / scope / amount / expiry check
                 ↓
Side-effect ledger
                 ↓
Deterministic ERP/WMS/TMS Connector
```

An Agent MUST NOT be allowed to self-assert its own authorization grant, approval limit, supplier qualification or other trusted policy fact.

## 4. Delegation / 委托授权

A `delegation_ref` identifies trusted authority stored/resolved outside the business message. Before a mutating action, the runtime MUST verify:

- trust domain / tenant;
- delegated Agent subject;
- allowed action;
- resource scope;
- monetary limit and currency when relevant;
- expiry and revocation state.

See `conformance/delegation-invariants-v0.3.0-alpha.md`.

## 5. Connector Contract / 企业系统连接器契约

A mutating ERP/TMS/WMS connector MUST declare recovery capabilities:

- stable idempotency key support;
- lookup by effect key / business correlation;
- compensation support;
- optional dry-run support.

Recovery mode is derived from capabilities:

1. stable-key deduplication → retry exact same effect key may be allowed;
2. lookup exists but no proven dedupe → reconcile before retry;
3. neither exists → manual reconciliation required after ambiguity.

## 6. External side effects / 外部副作用

Task reliability and transaction reliability remain separate.

```text
Task: Lease → Heartbeat → Fencing
Effect: Stable Effect Key → Reserve → Invoke → Confirm
                                  ↘ crash/timeout
                                    Reconcile → Retry / Confirm / Manual Review
```

A local `RESERVED` effect is an **unknown external outcome**, not proof that nothing happened.

## 7. Reconciliation / 对账

- `FOUND`: external system confirms effect; local ledger MAY be completed from external evidence.
- `NOT_FOUND`: automatic retry is allowed only when connector safety capabilities make replay safe.
- `UNKNOWN`: MUST fail closed to manual review or stronger evidence.

## 8. Compensation / 补偿

Compensation is an explicit business action, not database rollback. The runtime MUST use effect-specific handlers and MUST audit compensation success/failure.

## 9. Protocol bindings / 协议绑定

- **A2A**: executable alpha adapter for task-oriented Agent collaboration; no certification claim.
- **MCP 2026-07-28**: executable tool-binding subset; no complete implementation/certification claim.
- **AIP/GB-Z 185**: v0.3 verifies official architecture concepts (identity/description/discovery/interaction/tool invocation; data/message/task/session; point-to-point/group/hybrid) and maps A2EO vertically. Exact wire-level conformance remains pending exact official source message import/testing.

See `bindings/aip/official-mapping-v0.3.0-alpha.json` and `docs/manuals/06-bindings-guide-zh-en.md`.

## 10. Normative conformance / 规范符合性

Security/reliability/delegation/connector invariants form the normative alpha safety baseline. Each new MUST should map to focused tests in the conformance manifest.

## 11. Non-goals / 本版不做

No payment; no direct PLC/robot actuation; no production OAuth/OIDC/KMS/HA; no real vendor ERP/TMS connector; no legal/industry-standard claim; no wire-level AIP conformance claim.

# Connector & Reconciliation Invariants v0.3.0-alpha / 连接器与对账不变量

- **CON-001 Stable effect key** — Every external mutating operation MUST have a stable `effect_key` independent of Worker attempt count.
- **CON-002 Capability declaration** — A Connector MUST declare whether it supports stable-key idempotency, lookup-by-effect-key, and compensation.
- **CON-003 No blind retry** — If a mutating call has an unknown result and downstream idempotency is not proven, the runtime MUST NOT blindly replay it.
- **CON-004 Reconcile before retry** — If lookup-by-effect-key exists, reconciliation SHOULD precede replay after a crash/network ambiguity.
- **CON-005 External truth** — A positive reconciliation result MAY complete the local effect ledger using the external reference/evidence.
- **CON-006 Unknown stays unknown** — An `UNKNOWN` reconciliation result MUST NOT be converted into success or failure by guesswork; it requires manual review or stronger evidence.
- **CON-007 Compensation is semantic** — Compensation MUST use an explicit business handler. It MUST NOT be assumed to restore the world exactly to its prior state.
- **CON-008 Connector isolation** — ERP/WMS/TMS implementation details MUST remain outside the Core Profile; the Profile defines required behavior and safety properties.

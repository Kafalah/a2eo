# A2EO Core Profile v0.1.0-alpha / 核心规范 Alpha

Status / 状态：**Experimental Alpha / 实验性 Alpha**  
Scope / 范围：UC-001 — Industrial Emergency Spare-Part Procurement & Logistics Coordination / 工业紧急备件采购与物流协同。

## 1. Design boundary / 设计边界

A2EO defines domain semantics, workflow constraints and safety invariants. It does not define a new general Agent transport. / A2EO 定义领域语义、业务流程约束和安全不变量，不重新发明通用 Agent 传输协议。

Bindings to AIP, A2A and MCP remain separate from the Core Profile.

## 2. Core objects / 核心对象

`MaterialRequirement`, `RFQ`, `Quote`, `TransportOption`, `PurchaseOrder`, `Approval`, `Evidence`.

## 3. Core safety model / 核心安全模型

The normative security invariants are in `conformance/security-invariants-v0.1.0-alpha.md`.

Key requirements:

- Credentials MUST be bound to tenant/principal; a business header MUST NOT select identity.
- Governance facts such as approved supplier status and auto-approval limits MUST come from buyer-controlled trusted policy sources.
- Side-effecting operations MUST be idempotent; same key + different canonical request MUST fail.
- Task transitions MUST be atomic and legal; terminal states MUST NOT be overwritten by late results.
- Remote responses MUST match expected trace, correlation, sender, receiver, type and idempotency context before payload use.
- Replayed remote message identifiers MUST be rejected.
- Cross-object semantics MUST be validated, including part, route, destination, currency, quantity and finite non-negative time/cost values.
- Required delivery time SHOULD be represented as an absolute timestamp once a task is accepted, so queue/approval delay cannot reset the deadline.
- Human approval MUST NOT authorize an expired or stale plan snapshot.
- Security/policy uncertainty MUST fail closed.

## 4. Trusted vs untrusted data / 可信与不可信数据

Supplier-provided fields are commercial claims, not governance authority. In particular, a supplier MUST NOT be able to self-declare that it is an approved supplier. The buyer-side registry/policy system owns that fact.

The reference Policy recomputes goods cost from `unit_price × required_quantity`; a supplier-provided aggregate `goods_cost` is checked for consistency but is not authoritative.

## 5. Task states / 任务状态

```text
SUBMITTED -> WORKING -> INPUT_REQUIRED -> COMPLETED | REJECTED | CANCELED
                    \-> COMPLETED | FAILED
SUBMITTED -> CANCELED
```

Terminal states are immutable in the reference implementation.

## 6. Binding security / Binding 安全

The Core Profile intentionally does not place OAuth tokens or other transport credentials inside business payloads. AIP/A2A/MCP bindings should use their transport-layer authentication/authorization mechanisms and map authenticated principals into A2EO policy context.

## 7. Non-goals for this alpha / 本 Alpha 不解决

No real Purchase Order is created. No payment is executed. No PLC/robot control occurs. Production OAuth/OIDC/mTLS, workload identity, worker crash recovery after irreversible side effects, WORM audit storage and key management are not claimed as complete.

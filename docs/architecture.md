# A2EO Architecture / 架构说明 — v0.4.4-alpha

## 1. Architecture in one sentence / 一句话架构

A2EO separates **enterprise-operation semantics and safety invariants** from protocol bindings and vendor connectors.

> **Core defines WHAT. Binding / Connector defines HOW.**  
> **Core 定义 WHAT；Binding / Connector 定义 HOW。**

## 2. Layer model / 分层模型

```text
Agent / application layer
        |
        +---- MCP / A2A / AIP / future bindings
        |
        v
+---------------- A2EO Core ----------------+
| structured enterprise operation semantics |
| identity/delegation boundary               |
| authorization + policy + approval          |
| stable Effect + evidence                    |
| reconciliation + compensation              |
| exceptional manual resolution              |
+--------------------------------------------+
        |
        v
Enterprise Runtime
        |
        v
Connector SPI / SDK
        |
   +----+----+----+----+
   |    |    |    |    |
  ERP  MES  WMS  TMS  ...
```

FastAPI, SQLite, HTTP, Docker and vendor SDKs are implementation/connector concerns. They must not become mandatory Core semantics.

## 3. Trust and execution chain / 信任与执行链

```text
Natural Language
 -> Structured Intent
 -> Schema Validation
 -> Semantic Validation
 -> Trusted Identity / Delegation
 -> Authorization
 -> Policy
 -> Human Approval if required
 -> Deterministic Executor
 -> Enterprise Connector
 -> Enterprise System
 -> Evidence
```

An LLM may help interpret intent, but it cannot turn its own judgment into execution authority.

## 4. External side-effect state / 外部副作用状态

```text
Stable Effect Key -> RESERVE -> INVOKE -> CONFIRM
```

`RESERVED` intentionally means **the external outcome may be unknown**. A timeout, response loss or worker crash does not authorize blind replay.

Recovery must use the current operation's Connector Contract:

- stable remote idempotency guarantee -> exact-key replay may be safe;
- reliable lookup -> reconcile first;
- weak/eventually-consistent NOT_FOUND -> do not infer no effect;
- insufficient evidence -> fail closed to durable manual resolution.

## 5. Compensation / 补偿

Compensation is modeled as another Effect with its own stable key, lookup and idempotency guarantees. It is not assumed to be a database rollback and does not inherit forward-operation safety automatically.

## 6. Binding boundary / Binding 边界

AIP, A2A and MCP remain peer integration surfaces. A2EO does not claim to supersede them. Bindings translate external protocol objects into or out of A2EO's enterprise-operation model without moving transport-specific details into Core.

## 7. Domain profile boundary / 领域 Profile 边界

Industrial & Logistics is the first domain profile and current reference scenario. It validates emergency spare-part procurement and logistics coordination, but it is not the permanent scope ceiling. New domains should be added only when they produce real semantic requirements rather than cosmetic taxonomy.

## 8. Normative vs reference implementation / 规范与参考实现

- Normative/versioned: `spec/`, `schemas/`, explicitly marked `conformance/` invariants.
- Reference/test implementation: `connectors/`, `reliability/`, `hosted/`, `distributed/`, `external_sandbox/`.
- Binding-specific: `bindings/aip/`, `bindings/a2a/`, `bindings/mcp/`.

See `PROJECT_STRUCTURE.md` and `POSITIONING.md` for publication and claim boundaries.

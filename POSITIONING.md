# A2EO Positioning / 项目定位

**A2EO — Agent-to-Enterprise Operations**

> **Trusted execution and interoperability between agents and enterprise operations.**
>
> **面向智能体与企业业务操作之间的可信执行与互操作层。**

## What A2EO is / A2EO 是什么

A2EO provides protocol-agnostic enterprise-operation semantics and a trusted execution boundary for agents acting on real ERP/MES/WMS/TMS-style systems. It focuses on structured intent, validation, trusted identity/delegation, authorization, policy, deterministic execution, stable Effects, reconciliation, compensation, evidence and durable exceptional human resolution.

## Non-replacement principle / 非替代原则

**A2EO does not replace AIP, A2A, MCP or future Agent interaction protocols.**

AIP, A2A and MCP are supported as peer **Bindings**. They describe interaction surfaces and transport/protocol-specific HOW. A2EO Core defines the enterprise-operation WHAT and the safety/recovery semantics required before real side effects are accepted as known.

```text
MCP       A2A       AIP       future bindings
 |         |         |              |
 +---------+---------+--------------+
                   |
                   v
                 A2EO
      enterprise-operation Core
 authorization / policy / effects
 recovery / compensation / evidence
                   |
                   v
          Connector SPI / SDK
                   |
       ERP / MES / WMS / TMS / ...
```

**Core defines WHAT. Binding / Connector defines HOW.** Vendor APIs, HTTP, FastAPI, SQLite, Docker or a specific Agent protocol must not become Core semantics.

## Domain profiles / 领域 Profile

The current first domain profile is **A2EO Industrial & Logistics Profile**. The reference scenario remains **Industrial Emergency Spare-Part Procurement & Logistics Coordination**. Industrial & Logistics is the current reality-validation starting point, not A2EO's permanent scope ceiling. Future domain profiles may cover manufacturing, maintenance, procurement, warehouse, transportation or other enterprise operations when real PoC evidence justifies them.

## Version semantics / 版本语义

- **A2EO implementation release:** `0.4.3a0` / release label `v0.4.3-alpha`.
- **Industrial & Logistics Profile compatibility version:** `0.2.0-alpha`.
- **AIP exact wire subset:** `ACPs-spec-AIP-v02.01` Direct RPC subset.
- **A2A / MCP protocol versions:** independent from the A2EO implementation release.

## Claim boundary / 声明边界

This alpha may claim implemented/tested Core semantics, stable Effect handling, reconciliation, Compensation-as-an-Effect, durable manual exceptional resolution, Connector SPI/basic SDK, the documented AIP Direct RPC exact subset, experimental A2A/MCP bindings, deterministic sandboxes and the 170-test local baseline.

It must not claim Production Ready, Stable, Certified, Full AIP Conformance, A2A/MCP certification, real SAP/用友/金蝶 compatibility, Production IAM/HA, immutable production audit, or enterprise security certification without new evidence.

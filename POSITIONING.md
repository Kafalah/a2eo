# A2EO Positioning / 项目定位

**A2EO — Agent-to-Enterprise Operations**

> **A2EO does not replace AIP, A2A, MCP or future Agent interaction protocols.**  
> **A2EO 不替代 AIP、A2A、MCP 或未来的 Agent 交互协议。**

A2EO v0.4.4 uses a **China-first, Global-compatible** ecosystem strategy:

- **AIP** — primary China-facing binding; consume verified AIC/CAI/ACS trust context and AIP interaction identity;
- **A2A** — compatible Agent-to-Agent collaboration binding;
- **MCP** — compatible Tool / Resource binding;
- **A2EO Core** — protocol-neutral enterprise side-effect execution semantics;
- **Connector** — concrete ERP/MES/WMS/TMS behavior and external-truth reconciliation.

## Hard boundary

> **Core defines WHAT. Binding / Connector defines HOW.**

AIP/MCP/A2A may establish identity, discovery, communication, tool access or collaboration. That does not answer what to do when the enterprise side effect has an uncertain outcome.

A2EO owns the following problem space:

- stable Effect identity;
- reserve-before-invoke semantics;
- confirmation of real external effects;
- reconciliation after timeout/crash/response loss;
- per-operation Connector safety contracts;
- durable compensation-as-an-Effect;
- auditable human exceptional resolution;
- trusted delegation/policy for a concrete enterprise operation.

## AIP boundary in v0.4.4

A2EO consumes AIP trust context; it does not become an AIP CA, identity registry or security replacement.

```text
AIP: verified AIC / CAI / ACS / interaction context
                         ↓
                 AIPTrustContext
                         ↓
A2EO: delegation + stable effect + recovery + audit
                         ↓
                 Enterprise System
```

`ACS.skills` and other capability descriptions are never promoted into enterprise authority. The A2EO runtime must resolve authority from trusted server-side policy/delegation state.

The ACPs ecosystem mapping is pinned to release `2.1.0`; the exact AIP interaction wire subset remains `ACPs-spec-AIP-v02.01` Direct RPC. Trust-context channel metadata for group/hybrid/MQ does not claim complete Group/MQ SDK conformance.

## Non-goals / 非目标

v0.4.4 does not claim:

- official AIP / GB/Z 185 certification;
- production CAI/CA/Registry implementation;
- production IAM/HA/SLA;
- generic workflow-engine replacement;
- certified SAP/用友/金蝶/ERPNext interoperability;
- direct control of industrial safety systems.

## Short statement

**中文：** A2EO 是连接 AIP、MCP、A2A 等 Agent 生态，并保障 Agent 对 ERP、MES、WMS、TMS 等真实企业系统产生副作用时能够可靠确认、恢复、补偿和审计的企业执行层。

**English:** Connect with AIP / MCP / A2A. Execute enterprise effects safely with A2EO.

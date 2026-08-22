# A2EO Roadmap / 路线图

**Copyright 2026 Kafalah — Apache-2.0**

This roadmap communicates direction, not a contractual delivery promise. Safety/conformance evidence takes priority over calendar dates. / 本路线图用于表达方向，不构成交付时间承诺；安全性与一致性证据优先于时间表。

## Current: v0.4.4-alpha — AIP & ERP Interoperability / 中国本土化验证

Current focus:

- Chinese-first onboarding, English compatibility surface;
- AIP as the primary China-facing binding while MCP/A2A remain compatible;
- ACPs v2.1.0 Trust Context consumption without reimplementing AIP identity infrastructure;
- exact AIP v02.01 Direct RPC subset retained;
- real ERPNext Purchase Order Connector;
- response-lost-after-commit fault demo and external-truth reconciliation;
- three independent release gates: **85 Core + 72 Enterprise Interop + 34 Integration = 191 tests**.

Public goal: obtain real developer/ERP integration feedback rather than broaden protocol claims.

## Next alpha line: community + reality validation

Priorities are evidence-driven rather than feature-count-driven:

1. **External feedback loop** — triage public issues/discussions and turn recurring confusion into docs/tests.
2. **Enterprise reality reports** — capture real ERP/MES/WMS/TMS operation behavior: idempotency, lookup consistency, asynchronous cancel, partial success and manual reconciliation.
3. **Connector test kit** — turn dangerous connector-author mistakes into reusable negative conformance tests.
4. **SDK-neutral contract surface** — make schemas/vectors the source of truth rather than the Python implementation.
5. **Trusted Identity Adapter abstraction** — advance AIC/CAI/mTLS/OIDC/IAM integration boundaries without claiming production IAM.
6. **Shadow Evidence Comparison** — compare Agent proposal, human action, existing-system decision, policy decision and eventual outcome for PoC evidence.
7. **Late-response conflict policy** — strengthen interactions between remote late results and completed manual resolution.

## v0.5.x-alpha candidate direction

Only after the underlying contracts are stable enough:

- language-neutral conformance vectors;
- TypeScript basic SDK candidate;
- stronger Connector capability negotiation/versioning;
- richer evidence contract;
- expanded AIP exact mapping **only where current official primary sources can be verified**;
- first external Design Partner / Enterprise PoC feedback written back into profile/validation material.

## Beta readiness direction

A Beta should require more than additional code. Candidate gates include:

- repeat external contributors/reviewers;
- at least one real enterprise integration/design-partner validation cycle;
- stable migration/versioning rules for Connector contracts;
- Python SDK maturity plus at least one additional language SDK backed by shared vectors;
- documented operational/security limits;
- no known ambiguity that could authorize blind external mutation replay.

## Stable readiness direction

Stable is **not planned by date**. It should require demonstrated compatibility/process maturity, governance maturity, durable release/security practices, and enterprise validation. Production-grade IAM, HA, audit infrastructure, vendor connectors or certification may remain separate deliverables and must never be inferred from a Stable profile label alone.

## Explicitly not a near-term priority

- more fake agents for appearance;
- dashboard/fancy UI as the primary workstream;
- unverified SAP/用友/金蝶 compatibility claims;
- fake certification/industry-standard claims;
- direct LLM control of PLC/robot/industrial safety systems;
- real payment/banking automation in the alpha reference implementation.

## How roadmap decisions change / 路线如何调整

Open an issue/discussion with a concrete protocol, safety, interoperability or enterprise-reality gap. Strong proposals explain:

- what real scenario cannot currently be expressed safely;
- which layer should own the change;
- security/reliability failure modes;
- backward-compatibility impact;
- positive and negative conformance tests.

Final project-scope/release decisions remain governed by [`GOVERNANCE.md`](GOVERNANCE.md).

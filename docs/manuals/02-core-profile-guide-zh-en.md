# Core Profile Guide / 核心规范阅读指南

A2EO Core describes portable enterprise-operation semantics and safety requirements. It intentionally excludes vendor API details.

## Four reading layers / 四层阅读法

1. **Domain / 业务层** — RFQ, Quote, Purchase Order, Shipment, Approval, Evidence and other structured business objects.
2. **Lifecycle / 生命周期** — request -> decision -> authorized execution -> completion / rejection / unresolved exception.
3. **Trust / 信任层** — identity, delegation, authorization, policy and human approval are separate concepts.
4. **Execution / 执行层** — stable Effect identity, Connector Contract, reconciliation, compensation and evidence.

## What belongs in Core / 什么可以进入 Core

A rule belongs in Core when multiple enterprise systems need the same semantic or safety property. Examples: an operation must have a stable semantic identity; unknown external truth must not be rewritten as failure; capability is not authorization.

## What does not belong in Core / 什么不应进入 Core

SAP transaction codes, Kingdee/Yonyou field names, HTTP status handling, FastAPI, SQLite, Docker, vendor SDK objects or a single provider's retry headers belong in Binding/Connector/reference implementation layers unless they reveal a portable invariant.

## Versioned specifications / 版本化规范

Current release reuses earlier versioned semantic increments where they remain unchanged. Do not interpret a `v0.4.1` or `v0.4.2` invariant filename as obsolete merely because the implementation release is v0.4.3.

Read next: `spec/`, `schemas/`, `conformance/`, and `docs/architecture.md`.

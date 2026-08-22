# A2EO v0.4.4-alpha — AIP & ERP Interoperability Release

**Python distribution:** `0.4.4a0`  
**Status:** Experimental Public Alpha  
**Strategy:** China-first, Global-compatible  
**License:** Apache-2.0 · Copyright 2026 Kafalah

## Why this release exists

v0.4.4 is intentionally not a broad feature expansion. It turns A2EO's China-facing story into executable code:

1. Chinese becomes the primary onboarding language.
2. AIP becomes the primary China-facing Binding without replacing MCP/A2A.
3. ACPs v2.1.0 identity/trust evidence is projected into A2EO execution policy and audit.
4. A real ERPNext Purchase Order Connector demonstrates the response-lost-after-commit problem.

## Added

### AIP Trust Context

- `AIPTrustContext` separates upstream identity verification from A2EO enterprise authorization.
- exact fail-closed binding between authenticated AIC and AIP `senderId`;
- optional A2EO experimental CAI reference URI binding (not an ACPs-standardized URI);
- trusted ACS projection only from Registry / Discovery;
- active/AIC/protocol validation;
- Direct RPC / Group / Hybrid / MQ Inbox channel metadata for audit context;
- ACS skills remain advisory and never become enterprise authority;
- explicit version split: ACPs release `2.1.0` vs AIP interaction spec `02.01`.

The existing v02.01 Direct RPC exact-wire validator remains intact. v0.4.4 does **not** claim full AIP Group/MQ SDK conformance, CAI issuance, Registry implementation or GB/Z 185 certification.

### ERPNext reference Connector

- real Frappe/ERPNext REST `Purchase Order` create path;
- Token Auth;
- stable A2EO effect key persisted to a configurable ERPNext custom field;
- lookup/reconciliation by effect key;
- duplicate matches fail closed as `UNKNOWN`;
- default retry safety remains false;
- optional `effect_key_unique=True` only when the operator has a real server-side uniqueness guarantee;
- no fake generic Purchase Order compensation.

### Real response-loss demo

`examples/aip_erpnext_response_loss_demo.py` performs a real ERPNext create, deliberately discards the first successful confirmation, leaves the local Effect `RESERVED`, then reconciles against the existing Purchase Order.

### China-first docs

- Chinese primary `README.md` and English `README.en.md`;
- `docs/zh-CN/quickstart.md`;
- `docs/zh-CN/concepts.md`;
- `docs/zh-CN/aip-integration.md`;
- `docs/zh-CN/erpnext-demo.md`;
- English companion pages.

## Unchanged safety core

Stable Effect identity, reserve-before-invoke, external-truth reconciliation, per-operation Connector Contract, compensation-as-an-Effect and durable human exceptional control remain the core safety model.

## Verification target

- **85 Core**
- **72 Enterprise Interop**
- **34 Integration**
- **191 tests total**

These tests are A2EO project evidence only. They are not AIP official certification, ERPNext certification, GB/Z 185 certification or production-readiness certification.

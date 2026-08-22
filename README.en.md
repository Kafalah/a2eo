# A2EO — Agent-to-Enterprise Operations

**Safe execution semantics for AI Agents that mutate real enterprise systems.**  
**China-first · Global-compatible · Experimental Public Alpha**

[简体中文](README.md) | English · [Handbook](HANDBOOK.md) · [Roadmap](ROADMAP.md) · [Security](SECURITY.md)

> **v0.4.4-alpha / `0.4.4a0`** makes AIP the primary China-facing binding while retaining MCP and A2A compatibility. It adds an ACPs v2.1.0 Trust Context projection and a real ERPNext Purchase Order connector. A2EO does not replace AIP, MCP or A2A and does not reimplement their identity infrastructure.

## 30-second overview

A successful API call is not the same thing as a safely completed enterprise operation.

If an ERP commits a Purchase Order and the response is lost, a blind Agent retry can create a duplicate. A2EO assigns a stable Effect identity, records `RESERVED` before mutation, treats transport failure as an unknown outcome, and reconciles against external truth before any retry decision.

```text
AIP / A2A / MCP
       │
       ▼
 A2EO Binding Layer
       │
       ▼
 A2EO Execution Core
 Effect / Reconcile / Compensation / Audit
       │
       ▼
 Connector SPI
       │
       ▼
 ERP / MES / WMS / TMS
```

**AIP proves the trusted Agent subject and carries interaction context. A2EO decides whether this concrete enterprise operation is delegated and how its real-world side effect is safely completed and recovered.**

## AIP v2.1 Trust Context integration

`bindings.aip.AIPTrustContext` consumes already-verified AIP identity evidence and binds it to A2EO execution:

- authenticated AIC must match the AIP wire `senderId`;
- an optional CAI URI must resolve to the same AIC identity;
- trusted ACS metadata must come from Registry / Discovery and match an active AIC;
- Direct RPC, Group, Hybrid and MQ Inbox channels can carry the same principal/audit projection;
- ACS skills/capabilities are advisory metadata, **never enterprise authorization**;
- server-side A2EO Delegation / Policy remains required for the concrete action.

Versioning is intentionally explicit: the upstream ACPs ecosystem release is **2.1.0**, while the exact AIP interaction wire subset remains pinned to `ACPs-spec-AIP-v02.01`.

See [`docs/en/aip-integration.md`](docs/en/aip-integration.md).

## Real ERPNext reference connector

`ERPNextPurchaseOrderConnector` uses the Frappe/ERPNext REST API to create real Purchase Orders. It persists the stable A2EO effect key in a configurable custom field and can reconcile by that key after a response loss.

The connector defaults to fail-closed behavior: lookup support does not automatically mean retry safety. `effect_key_unique=True` must only be enabled when the ERPNext field is actually configured with a server-side uniqueness guarantee. v0.4.4 also deliberately does not pretend that generic Purchase Order cancellation is universally safe compensation.

See [`docs/en/erpnext-demo.md`](docs/en/erpnext-demo.md).

## 5-minute quickstart

```bash
git clone https://github.com/Kafalah/a2eo.git
cd a2eo
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .
a2eo happy
```

Run the three independent gates:

```bash
python scripts/run_core_gate.py
python scripts/run_enterprise_interop_gate.py
bash scripts/run_integration_gate.sh
```

v0.4.4 release baseline target:

```text
85 Core
72 Enterprise Interop
34 Integration
191 tests
```

These are A2EO project tests, not AIP certification, ERPNext certification, national-standard certification or a production-readiness claim.

## Core invariants

- Agent capability is not enterprise authorization.
- `RESERVED` means unknown external outcome, not “nothing happened.”
- Timeout does not prove rollback.
- Connectors perform no hidden mutation retry.
- Weak `NOT_FOUND` cannot authorize a non-idempotent replay.
- External truth drives reconciliation.
- Compensation is itself a side effect with its own recovery window.
- Unprovable cases enter durable, auditable human exceptional control.

## What A2EO is not

A2EO is not a China-specific replacement for MCP, not a competing AIP protocol, not a generic workflow engine, not a production IAM/CA/Registry implementation, and not a certified connector suite.

> **Connect with AIP / MCP / A2A. Execute enterprise effects safely with A2EO.**

## Documentation

- China-first Quickstart: [`docs/zh-CN/quickstart.md`](docs/zh-CN/quickstart.md)
- English Quickstart: [`docs/en/quickstart.md`](docs/en/quickstart.md)
- AIP integration: [`docs/en/aip-integration.md`](docs/en/aip-integration.md)
- ERPNext demo: [`docs/en/erpnext-demo.md`](docs/en/erpnext-demo.md)
- Handbook: [`HANDBOOK.md`](HANDBOOK.md)
- Positioning: [`POSITIONING.md`](POSITIONING.md)

## Status

v0.4.4-alpha remains an **Experimental Public Alpha**. It provides executable reference semantics and regression evidence; it does not claim production HA, vendor certification, official AIP conformance/certification, or direct industrial safety-system control.

Apache License 2.0 · Copyright 2026 Kafalah

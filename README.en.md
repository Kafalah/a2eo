# A2EO — Agent-to-Enterprise Operations

**A safer execution layer for AI Agents changing real enterprise state.**  
**China-first · Global-compatible · Experimental Public Alpha**

[中文主文档](README.md) | [Chinese docs](docs/zh-CN/README.md) | [Security](SECURITY.md)

> **v0.4.5-alpha / `0.4.5a0` — Chinese Documentation & AIP Trust Release.** This release makes Chinese onboarding a first-class path and extends verified AIP trust into concrete server-side enterprise authority and durable Effect evidence. MCP/A2A remain compatibility bindings.

## The problem

An ERP may commit a purchase order and lose the HTTP response. A blind retry can create a duplicate. A2EO treats this as an uncertain external Effect rather than assuming timeout means rollback.

```text
AIP / MCP / A2A
       ↓
  A2EO Binding
       ↓
Identity projection / Delegation / Authorization
Stable Effect / Reconciliation / Compensation / Evidence
       ↓
Connector
       ↓
ERP / MES / WMS / TMS
```

## v0.4.5: AIP Trust Context v2

A2EO consumes an upstream verified AIP identity. It does not issue AIC/CAI or operate an AIP CA/Registry. `AIPEnterpriseAuthorityContext` binds that trusted principal to an A2EO server-side delegation and a concrete operation decision, then persists sanitized evidence with the Effect.

**Capability is not authority.** ACS skills remain advisory metadata.

The release distinguishes ACPs ecosystem release `2.1.0` from the verified AIP interaction wire subset `ACPs-spec-AIP-v02.01`.

## First run

```bash
python -m pip install -e .
a2eo doctor
a2eo cn-quickstart
```

The Chinese quickstart intentionally requires no ERPNext, Docker, AIP CA or Registry. It demonstrates the full trust → delegation → authorization → Effect → evidence chain locally before the real ERPNext fault-injection demo.

## Documentation

Chinese is the primary documentation path in v0.4.5: [`docs/zh-CN/README.md`](docs/zh-CN/README.md). Historical bilingual manuals remain for link compatibility.

## Verification

```bash
python scripts/run_release_gate.py
```

Project tests are A2EO regression/conformance evidence only. They are not official AIP, ERPNext, vendor, GB/Z 185 or production certification.

## Status

Experimental Public Alpha. No production HA, vendor certification, official AIP certification, production IAM/CA, or unattended high-risk industrial-control claim.

Apache-2.0 · Copyright 2026 Kafalah

# A2EO Project Structure / 项目结构

**Publication structure baseline: v0.4.5-alpha**  
**公开发布结构基线：v0.4.5-alpha**

> This is the current release-ready repository layout, not a promise that the layout will never change. Structural changes must remain versioned, reviewable, and reflected in this document.  
> 这是当前面向开源发布整理后的结构基线，并不意味着后续目录永远不再调整。后续结构变化必须版本化、可审查，并同步更新本文档。

## 1. Layering / 分层

A2EO keeps one hard boundary:

> **Core defines WHAT. Bindings and Connectors define HOW.**  
> **Core 定义 WHAT；Binding / Connector 定义 HOW。**

```text
Industrial / Logistics Semantics + Workflow + Safety
                         │
                         ▼
                    A2EO Core
                         │
             ┌───────────┼───────────┐
             ▼           ▼           ▼
          AIP Binding  A2A Binding  MCP Binding
             └───────────┼───────────┘
                         ▼
               Enterprise Runtime
                         ▼
                Connector SPI / SDK
                         ▼
                 ERP / MES / WMS / TMS
```

FastAPI, SQLite, HTTP, Docker, vendor SDKs and vendor-specific APIs belong to implementation/connector layers and must not become Core requirements.

## 2. Repository map / 仓库地图

```text
a2eo-v0.4.5-alpha/
├── LICENSE                         # Apache License 2.0 authoritative text
├── NOTICE                          # copyright / attribution notice
├── COPYRIGHT                       # concise copyright declaration
├── README.md                       # 中文主 landing page
├── README.en.md                    # English landing page
├── HANDBOOK.md                     # documentation entry point
├── PROJECT_STRUCTURE.md            # this structure contract
├── SECURITY.md                     # security boundary and reporting guidance
├── CONTRIBUTING.md                 # contribution workflow
├── GOVERNANCE.md                   # project roles, decisions and maintainer boundary
├── ROADMAP.md                      # evidence-driven public roadmap
├── CODE_OF_CONDUCT.md              # community behavior policy
├── SUPPORT.md                      # support routing / no-SLA boundary
├── CHANGELOG.md
├── RELEASE_CHECKLIST.md
├── RELEASE_NOTES_v0.4.4-alpha.md
├── MANIFEST.in                     # explicit source-distribution publication payload
│
├── spec/                            # [Normative] Core Profile: vendor-neutral WHAT
├── schemas/                         # [Normative] machine-readable domain/contracts
├── governance/                      # [Normative/Reference] trusted delegation model
├── conformance/                     # invariants, manifests, validation mappings
│
├── bindings/
│   ├── aip/                         # AIP v02.01 exact wire + ACPs v2.1 Trust Context
│   ├── a2a/                         # experimental A2A mapping/adapter
│   └── mcp/                         # experimental MCP tool-binding subset
│
├── connectors/
│   ├── capabilities.py              # per-operation forward + compensation guarantees
│   ├── spi.py                       # Connector Descriptor / SPI
│   ├── sdk.py                       # basic Python Connector SDK
│   ├── http.py                      # HTTP adapter; no hidden mutation retry
│   ├── sandbox.py                   # deterministic in-process reference sandbox
│   └── erpnext.py                   # real ERPNext Purchase Order reference Connector
│
├── reliability/
│   ├── effects.py                   # stable key -> RESERVE -> INVOKE -> CONFIRM
│   ├── reconciliation.py            # external-truth reconciliation
│   ├── connector_runtime.py         # forward + Compensation-as-an-Effect runtime
│   └── manual_control.py            # durable exceptional human resolution
│
├── hosted/                          # research/reference hosted runtime; not production HA
├── distributed/                     # multi-agent integration reference process set
├── external_sandbox/                # test-only HTTP/SQLite ERP failure-injection service
├── src/a2eo/                     # installable package entry modules
│
├── tests/                            # Core / Enterprise Interop / Integration regression tests
├── scripts/                          # isolated gates, release checks, wheel/sdist + publication-tree audits
├── .github/                        # Issue/PR templates, CODEOWNERS, Dependabot, CI/publish workflows
├── docs/
│   ├── zh-CN/                        # China-first Quickstart / concepts / AIP / ERPNext
│   ├── en/                           # English companion docs
│   ├── introduction.zh-CN.md          # legacy bilingual-era Chinese introduction
│   ├── introduction.en.md             # English onboarding / project introduction
│   ├── manuals/                      # bilingual technical manuals
│   ├── poc/                          # PoC/reality-validation material
│   ├── licensing-zh-en.md            # licensing scope explanation
│   ├── public-release-guide-zh-en.md  # GitHub/PyPI publication settings
│   └── references.md                 # standards/reference provenance
├── reports/                          # current execution evidence + clearly marked historical reports
├── deploy/                           # experimental deployment/reference assets
└── config/                           # example/non-secret configuration
```

## 3. Public open-source surface / 公开开源层

The project-original protocol/profile specifications, schemas, basic SDK, open reference implementation, conformance material, tests and documentation in this repository are licensed under **Apache-2.0**, unless a specific file explicitly states otherwise. See `LICENSE`, `NOTICE`, `COPYRIGHT`, and `docs/licensing-zh-en.md`.

本仓库项目原创的协议/Profile 规范、Schema、基础 SDK、开放参考实现、一致性材料、测试和文档采用 **Apache-2.0**；具体以 `LICENSE`、`NOTICE`、`COPYRIGHT` 和 `docs/licensing-zh-en.md` 为准。

Third-party standards, dependencies, trademarks and vendor APIs are not relicensed by A2EO.

## 4. Normative vs reference / 规范与参考实现边界

- `spec/`, normative schemas and explicitly marked conformance invariants define project requirements.
- Root `schemas/*.schema.json` remain the schema source of truth and are also mapped directly into the Python wheel as `a2eo.schemas` package resources; the wheel must not depend on a repository checkout to validate scenarios.
- `connectors/`, `reliability/`, `hosted/`, `distributed/`, and `external_sandbox/` demonstrate or test those requirements; implementation choices are not automatically normative.
- `external_sandbox/` is deliberately a failure-injection test service. It is **not** SAP/用友/金蝶 or any vendor compatibility evidence.
- AIP coverage remains the verified `ACPs-spec-AIP-v02.01` Direct RPC exact subset already documented in the repository. Full Streaming, Notification, Group/MQ, certification and full official SDK parity remain **Not Verified**.

## 5. Gate ownership / 三道 Gate

Release verification remains intentionally separated into independent processes:

```text
Core Gate                 -> Core/Profile/security invariants
Enterprise Interop Gate   -> bindings + Connector/SDK + enterprise safety
Integration Gate          -> process/network/crash-window lifecycle
```

A single passing Integration assertion set is not evidence that the other two gates ran, and CI must invoke all three explicitly.

## 6. Change rule / 后续修改规则

This layout is the **current open-source publication baseline** and is **not immutable**; it is not an immutable architecture artifact. A future release may add, rename or split directories when a real protocol, security, reliability, enterprise-validation or contributor need justifies it. Such changes should update `PROJECT_STRUCTURE.md`, release notes, conformance manifest, and relevant tests in the same change.

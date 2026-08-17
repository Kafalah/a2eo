# A2EO Handbook / 项目总手册入口

**A2EO v0.4.3-alpha — Agent-to-Enterprise Operations**  
**Copyright 2026 Kafalah — Apache-2.0**

This file is the documentation router for people who do not yet know the repository. It is intentionally shorter than the technical manuals but more structured than a file list. / 本文件用于帮助第一次进入仓库的人快速找到正确阅读路线。

## 1. 10-minute understanding path / 10 分钟理解路线

1. Read the [English Introduction](docs/introduction.en.md) or [中文介绍手册](docs/introduction.zh-CN.md).
2. Run `a2eo happy` using the [Quickstart](docs/manuals/01-quickstart-zh-en.md).
3. Read [Architecture](docs/architecture.md) to understand **Core WHAT / Binding & Connector HOW**.
4. Read [Execution Safety Model](docs/execution-safety-model-zh-en.md) for stable Effect, UNKNOWN and fail-closed recovery.

After these four steps, a new reader should understand what A2EO is, what it is not, where it sits relative to AIP/A2A/MCP, and why enterprise side effects require more than ordinary API retry logic.

## 2. Connector implementer path / Connector 开发路线

Read in this order:

`Project overview -> Connector Development -> Enterprise Safety Contract -> Reconciliation -> Compensation/Manual Resolution -> Conformance`

- [Project Overview](docs/manuals/00-project-overview-zh-en.md)
- [Connector Development](docs/manuals/04-connector-development-guide-zh-en.md)
- [Enterprise Safety + per-operation Connector Contract](docs/manuals/11-enterprise-safety-connector-contract-v0.4.1-zh-en.md)
- [Reconciliation & Saga](docs/manuals/05-reconciliation-saga-guide-zh-en.md)
- [Compensation-as-an-Effect + durable manual resolution](docs/manuals/12-compensation-manual-resolution-v0.4.2-zh-en.md)
- [Conformance Testing](docs/manuals/07-conformance-testing-guide-zh-en.md)

The implementation rule is simple: **never claim retry/recovery safety from a Connector-wide label when the actual guarantee is operation-specific.**

## 3. Security / reviewer path / 安全与审查路线

- [Security & Delegation](docs/manuals/03-security-delegation-guide-zh-en.md)
- [SECURITY.md](SECURITY.md)
- [POSITIONING.md](POSITIONING.md)
- [Compatibility Matrix](docs/compatibility-matrix-zh-en.md)
- `conformance/` invariants and current manifest
- `tests/` negative/regression suites

Reviewers should keep three boundaries separate: authentication is not authorization; Agent capability is not authority; transport failure is not business truth.

## 4. Enterprise PoC path / 企业 PoC 路线

- [Hosting & Enterprise PoC](docs/manuals/08-hosting-poc-guide-zh-en.md)
- `docs/poc/`
- [Public Release / Reality Validation guidance](docs/public-release-guide-zh-en.md)
- [ROADMAP.md](ROADMAP.md)

Recommended progression remains **offline simulation -> shadow mode -> human-approved mutation -> narrowly delegated autonomy**. A real PoC must gather operation-level evidence about idempotency, lookup consistency, compensation and auditability before any compatibility claim is expanded.

## 5. Release / reviewer path / 发布与发布审查路线

- [RELEASE_NOTES_v0.4.3-alpha.md](RELEASE_NOTES_v0.4.3-alpha.md)
- [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)
- [Public Release Guide](docs/public-release-guide-zh-en.md)
- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)
- `reports/`
- `.github/workflows/ci.yml`
- `.github/workflows/publish-pypi.yml`

Current local verification target: **85 Core + 51 Enterprise Interop + 34 Integration = 170 tests**. Public CI on the exact published commit is still a separate release gate.

## 6. Manual index / 完整手册索引

All manuals live in [`docs/manuals/`](docs/manuals/README.md). The version suffix on a manual/invariant identifies when that semantic contract was introduced; an older suffix does not automatically mean it is obsolete. v0.4.3 deliberately preserves the v0.4.1 Connector Contract and v0.4.2 Compensation semantics because this release focuses on publication closure rather than inventing new safety states.

## 7. Governance and community / 治理与社区

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [GOVERNANCE.md](GOVERNANCE.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [SUPPORT.md](SUPPORT.md)
- [LICENSE](LICENSE) / [NOTICE](NOTICE) / [COPYRIGHT](COPYRIGHT)

If you are unsure where to begin, use the 10-minute path first rather than reading the repository alphabetically.

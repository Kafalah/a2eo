# A2EO v0.4.4-alpha Manuals / 项目手册索引

All documentation required to understand the public alpha ships inside the repository. / 公开 Alpha 所需的理解、运行、审查与发布资料均随仓库发布。

## Fast paths / 快速路线

- **10-minute understanding / 10 分钟理解**: `../../docs/introduction.zh-CN.md` or `../../docs/introduction.en.md` -> `00` -> `01`
- **Connector developer**: `04` -> `11` -> `05` -> `12` -> `07`
- **Security reviewer**: `03` -> `11` -> `12` -> `07`
- **Enterprise PoC**: `08` -> `../poc/` -> `09`

## Manuals

1. `00-project-overview-zh-en.md` — 项目定位 / Project overview
2. `01-quickstart-zh-en.md` — 快速开始 / Quick start
3. `02-core-profile-guide-zh-en.md` — Core 分层与规范阅读 / Core profile guide
4. `03-security-delegation-guide-zh-en.md` — 安全与委托授权 / Security & delegation
5. `04-connector-development-guide-zh-en.md` — Connector Contract / ERP-MES-WMS-TMS integration
6. `05-reconciliation-saga-guide-zh-en.md` — 对账与补偿 / Reconciliation & Saga
7. `06-bindings-guide-zh-en.md` — AIP / A2A / MCP Binding
8. `07-conformance-testing-guide-zh-en.md` — 符合性测试 / Conformance testing
9. `08-hosting-poc-guide-zh-en.md` — 托管参考实现与企业 PoC
10. `09-release-governance-guide-zh-en.md` — 发布与治理 / Release & governance
11. `10-enterprise-interop-v0.4-zh-en.md` — Enterprise Interop increment
12. `11-enterprise-safety-connector-contract-v0.4.1-zh-en.md` — per-operation Connector Contract and abnormal recovery
13. `12-compensation-manual-resolution-v0.4.2-zh-en.md` — Compensation-as-an-Effect + durable exceptional resolution

The suffix on manuals 10–12 identifies the semantic increment in which the contract was introduced. These documents remain current inputs to v0.4.4; they are not stale merely because their filenames contain v0.4.1/v0.4.2.

## Public release / 公开发布

- [`../public-release-guide-zh-en.md`](../public-release-guide-zh-en.md) — GitHub/PyPI publication and community settings.
- [`../../RELEASE_NOTES_v0.4.4-alpha.md`](../../RELEASE_NOTES_v0.4.4-alpha.md) — current release scope.

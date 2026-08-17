# Public Release Guide / 公开发布操作指南

**Target:** `v0.4.3-alpha` public pre-release  
**Canonical repository assumed by package metadata:** `https://github.com/Kafalah/a2eo`

This document separates repository preparation from hosting-platform settings that cannot be encoded entirely in Git. / 本文区分“仓库中已经写入的发布配置”和“必须在 GitHub/PyPI 网页端完成的设置”。

## 1. Repository publication / GitHub 发布

Recommended sequence:

1. Create the public repository `Kafalah/a2eo` with default branch `main`.
2. Push this final v0.4.3-alpha tree.
3. Confirm all CI jobs pass on GitHub: Core, Enterprise Interop, Integration, Release Integrity.
4. Enable **GitHub Discussions** for design/Q&A/community conversation.
5. Enable **Private Vulnerability Reporting** and security advisories.
6. Enable Dependabot alerts/security updates; `.github/dependabot.yml` handles scheduled version-update PRs.
7. Protect `main` with a ruleset: require pull request review and the four CI checks; block force-push/deletion for normal contributors.
8. Review repository description/topics and set the website/documentation link if a docs site is later added.
9. Create tag `v0.4.3-alpha` on the verified commit.
10. Create a GitHub **Pre-release**, not a Stable release.

Suggested repository description:

> Trusted execution and interoperability layer for AI agents performing governed enterprise operations across ERP/MES/WMS/TMS-style systems. Apache-2.0 experimental alpha.

Suggested topics:

`ai-agents`, `interoperability`, `industrial-ai`, `logistics`, `erp`, `mcp`, `a2a`, `aip`, `agent-safety`, `python`

## 2. GitHub community surface / 社区入口

The repository ships:

- `CONTRIBUTING.md`
- `GOVERNANCE.md`
- `CODE_OF_CONDUCT.md`
- `SUPPORT.md`
- `SECURITY.md`
- `.github/ISSUE_TEMPLATE/*.yml`
- `.github/pull_request_template.md`
- `.github/CODEOWNERS`

Recommended Discussion categories after enabling Discussions:

- Announcements
- Q&A
- Protocol Design
- Connector Design
- Enterprise Reality
- Ideas
- Show & Tell

Security reports must not be redirected to public Discussions/Issues.

## 3. PyPI Trusted Publishing / PyPI OIDC

The repository ships `.github/workflows/publish-pypi.yml` using PyPI Trusted Publishing. It intentionally does not use a long-lived `PYPI_TOKEN`.

Before the first publication:

1. Create/confirm the PyPI project name `a2eo` when ready.
2. In GitHub, create an environment named `pypi`; optionally require a maintainer approval before deployment.
3. In PyPI Trusted Publishers, configure the GitHub repository owner `Kafalah`, repository `a2eo`, workflow `publish-pypi.yml`, environment `pypi`.
4. Publish the GitHub pre-release only after CI is green on the tagged commit.
5. The workflow builds the distribution, re-verifies the release and publishes via OIDC.

The Python version is `0.4.3a0`, while the Git tag/release name is `v0.4.3-alpha`.

## 4. Release text / Release 页面建议

Title:

> A2EO v0.4.3-alpha — Public Alpha Release Candidate

Opening:

> A2EO is an experimental industrial/logistics interoperability profile and safety execution layer for AI agents interacting with enterprise systems. v0.4.3-alpha closes the public-release surface around the already verified side-effect, Connector Contract, Compensation-as-an-Effect and durable exceptional human-resolution semantics, with improved onboarding and release evidence hygiene. This release is Apache-2.0 and verified by three independent gates (170 tests), but does not claim production readiness, vendor certification or full AIP conformance.

Then link to `RELEASE_NOTES_v0.4.3-alpha.md` and the Quickstart.

## 5. First-week community work / 首周工作

Do not immediately optimize for star count. Prioritize external validation:

- respond quickly to reproducible installation/documentation issues;
- label `good first issue` only on genuinely bounded tasks;
- ask Connector/enterprise reporters for operation-level semantics, not confidential vendor data;
- convert repeated questions into docs/tests;
- record claim-boundary corrections visibly;
- invite 3–5 knowledgeable reviewers from enterprise architecture, ERP integration and agent infrastructure communities.

## 6. First 30–90 days / 30–90 天

Success signals:

- external users actually run the gates/SDK;
- first external PR and repeat contributor;
- real Connector-contract reality reports;
- at least one Design Partner discussion/PoC boundary review;
- issues result in protocol/test improvements rather than only feature requests.

Commercial work should initially focus on **Design Partners**, not turning the reference implementation into a large SaaS. The public layer remains Profile/Schema/basic SDK/reference/conformance/docs; future commercial value can live in enterprise gateways, governed runtimes, vendor connectors, private deployment, advanced policy/audit/HA/SLA/support.

## 7. Claim checklist before every announcement / 每次宣传前

Never imply without evidence:

- industry-standard status;
- official AIP/A2A/MCP certification;
- full wire conformance;
- SAP/用友/金蝶 compatibility;
- production IAM/HA/security certification;
- safe unattended use for real purchasing/payment/industrial safety control.

Prefer concrete statements about what is implemented/tested in the tagged release.

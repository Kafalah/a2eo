# A2EO v0.4.3-alpha Release Notes

**Agent-to-Enterprise Operations**  
**Python distribution version:** `0.4.3a0`  
**Status:** Experimental Public Alpha / Public Release Candidate  
**License:** Apache-2.0 — Copyright 2026 Kafalah

## Release theme / 本轮主题

**Publication Closure, Documentation UX & Release Evidence Hygiene**  
**发布层收口、文档可理解性与发布证据整理**

v0.4.3-alpha deliberately does **not** invent new Core states or broaden protocol/vendor compatibility claims. It takes the verified v0.4.2 safety baseline and makes the repository easier for an external developer, reviewer or enterprise architect to understand, run, inspect and publish.

## Added / 新增

- Dedicated Chinese project introduction: `docs/introduction.zh-CN.md`.
- Dedicated English project introduction: `docs/introduction.en.md`.
- Role-based documentation routes in `HANDBOOK.md` for first-time readers, Connector developers, security reviewers, Enterprise PoC and release review.
- Current v0.4.3 conformance manifest with explicit distinction between implementation release `0.4.3a0` and Industrial & Logistics profile compatibility identity `0.2.0-alpha`.
- Current release verification/evidence files regenerated from the v0.4.3 tree.
- Reproducible `scripts/audit_publication_tree.py` for metadata parsing, link integrity, legacy identity, credential-pattern, path-leak and runtime-junk checks.
- Explicit sdist verification in addition to wheel verification.

## Changed / 调整

- Public implementation version advanced from `0.4.2a0` to `0.4.3a0` across package, Hosted API, A2A implementation metadata and MCP server metadata.
- README now exposes the project problem, relationship to AIP/A2A/MCP, value proposition, quickstart, architecture map, reading routes and Claim Boundary in one landing page.
- `docs/architecture.md` was rewritten from the historical v0.0.3 service graph into the current A2EO layered architecture.
- Manuals 02–09 were expanded from short placeholders into actionable engineering guidance.
- Compatibility matrix now separates current implementation status from unchanged historical exact-mapping/invariant versions.
- Release/publication documentation now targets v0.4.3-alpha.
- Release consistency regression moved to `tests/test_release_consistency_v043.py` without increasing the test-count baseline.
- Hosted/distributed service-facing version metadata is now aligned with `0.4.3a0`; stale `0.0.4-preview` / `0.0.3` health/banner identities are rejected by release consistency.
- Packaging metadata now uses the current SPDX/PEP 639 license expression and project-level license files; avoidable Setuptools deprecation warnings were removed.
- CI Release Integrity now builds and validates both wheel and sdist; artifact upload/download actions were refreshed to current supported major lines for the public workflow.

## Preserved by design / 有意保持不变

- **Core defines WHAT. Binding / Connector defines HOW.**
- A2EO does **not** replace AIP, A2A, MCP or future Agent interaction protocols.
- Industrial & Logistics remains the first Domain Profile rather than the permanent project scope.
- Stable Effect semantics: `RESERVE -> INVOKE -> CONFIRM`.
- `RESERVED` means external outcome unknown.
- Operation-level Connector Contracts and strong/weak NOT_FOUND distinction.
- Compensation-as-an-Effect and durable exceptional human resolution from v0.4.2.
- AIP `ACPs-spec-AIP-v02.01` Direct RPC exact subset claim boundary; no full-conformance claim.
- Existing versioned schema/invariant identifiers remain unchanged where their semantics did not change.

## Verification target / 验证基线

- **85 Core** tests
- **51 Enterprise Interop** tests
- **34 Integration** tests
- **170 tests total**
- release consistency
- compileall
- wheel build + metadata/license/schema verification
- isolated installed-wheel CLI smoke test
- project-process residue check
- static repository/publication audit

## Claim boundary / 声明边界

v0.4.3-alpha may be described as an implemented/tested experimental public alpha for the documented surfaces. It must not be presented as Production Ready, Stable, Certified, full AIP/A2A/MCP conformance, real SAP/用友/金蝶 compatibility, Production IAM/HA, immutable production audit or enterprise security certification.

## External release gates still required / 仍需在外部完成

Local verification does not substitute for public CI. Before the final public tag/package publication:

1. push this exact tree to the canonical public repository;
2. require Core, Enterprise Interop, Integration and Release Integrity to pass on public CI;
3. confirm PyPI project/Trusted Publisher configuration;
4. complete final name/trademark review;
5. tag the exact CI-green commit as `v0.4.3-alpha` pre-release;
6. generate final source ZIP/sdist/wheel and external `SHA256SUMS` from that release build.

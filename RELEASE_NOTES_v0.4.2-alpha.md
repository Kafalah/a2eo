# A2EO v0.4.2-alpha Release Notes

**Copyright 2026 Kafalah — Apache-2.0**

## Theme / 主题

**Open-source release hardening: compensation safety, durable exceptional resolution, release integrity and Apache-2.0 publication surface.**

This remains an experimental alpha. It does not claim production readiness, vendor certification, official AIP certification, or full AIP wire conformance.


## A2EO identity migration / 一级品牌迁移

This release candidate adopts **A2EO — Agent-to-Enterprise Operations** as the project and implementation identity before public release. The former project-level AIP-prefixed identity is retired from the publication surface. **AIP remains fully supported as a Binding alongside A2A and MCP; A2EO does not replace any of them.**

Industrial & Logistics is retained as the first **A2EO Domain Profile**, not as the permanent project scope. The implementation release version is `0.4.2a0`; the Industrial & Logistics Profile compatibility version remains `0.2.0-alpha`. Hosted service and MCP implementation metadata report `0.4.2a0`, while the A2A profile metadata continues to report `0.2.0-alpha`.

Schema `$id` values now use `urn:a2eo:schema:...` identifiers rather than claiming an HTTPS canonical domain that is not yet fixed for the project. See [`POSITIONING.md`](POSITIONING.md).

## Public release closure / 发布层最终收口

The final public-release packaging pass keeps the protocol version unchanged and improves the external developer/community surface:

- 30-second project explanation and tested 5-minute source-install path;
- installable `a2eo` CLI entry point with `--help` / `--version`;
- package version drift repaired (`a2eo.__version__ == 0.4.2a0`);
- normative root JSON Schemas are packaged directly as `a2eo.schemas` resources, so the installed CLI no longer depends on repository-relative schema paths;
- roadmap, support and community conduct files;
- structured Issue Forms, PR template and CODEOWNERS;
- Dependabot configuration;
- PyPI Trusted Publishing workflow using GitHub OIDC, with build/verification separated from the OIDC-enabled publish job;
- public-release guide covering GitHub Discussions, private vulnerability reporting, branch rules and PyPI environment configuration.

This is publication-layer hardening, not a claim that the protocol has become Stable.

## Added / 新增

- **Compensation-as-an-Effect** with an independent durable Effect key and `RESERVE -> INVOKE -> CONFIRM` lifecycle.
- Independent compensation recovery guarantees in per-operation Connector Contracts:
  - stable compensation idempotency;
  - compensation lookup;
  - authoritative compensation NOT_FOUND semantics.
- Compensation lookup/reconciliation and durable human fallback.
- Durable `manual_interventions` state with known facts, unknown facts, evidence, allowed resolutions and resolution record.
- `UNRESOLVED` Effect state for human-aborted automation where external truth is still unknown.
- External HTTP/SQLite compensation crash-window fault injection and tests.
- Apache License 2.0 `LICENSE`, `NOTICE`, `COPYRIGHT`, licensing guidance, contributor guidance and maintainer governance.
- Publication-oriented final project structure baseline (`PROJECT_STRUCTURE.md`), explicitly versionable rather than immutable.
- CI/release consistency checks covering all three independent gates.

## Fixed / 修复

- **BUG-V042-001 — CI false confidence:** public CI omitted the Enterprise Interop Gate, so a green workflow did not prove Connector/enterprise safety regression coverage. CI now runs Core, Enterprise Interop and Integration explicitly.
- **BUG-V042-002 — stale release driver counts:** `scripts/run_release_gate.sh` still advertised/used v0.4.0-era 85/27/24 counts. Release metadata is now manifest-driven/checked at v0.4.2 counts.
- **BUG-V042-003 — compensation treated too much like local rollback:** external compensation had no independent durable crash window. It is now a first-class Effect.
- **BUG-V042-004 — forward capability could conceptually bleed into compensation recovery:** compensation replay/lookup guarantees are now separate contract fields.
- **BUG-V042-005 — unresolved manual abort destroyed truth:** `ABORT_UNRESOLVED` previously closed the Effect as `FAILED`, incorrectly converting UNKNOWN into known failure. It now closes as `UNRESOLVED` and cannot auto-replay.
- **BUG-V042-006 — manual intervention was not a durable workflow object:** exceptional operator work is now persisted and idempotently reopened rather than recreated as transient API output.
- **BUG-V042-007 — completed compensation replay accepted changed intent:** a caller could re-enter a compensated parent with a different reason/payload/key and receive the old result as if it were the same replay. Replays now require exact recorded intent/key consistency.
- **BUG-V042-008 — external sandbox compensation could not model timeout-after-commit/response loss:** persistent compensation records and fault injection now reproduce these windows over a process/HTTP boundary.
- **BUG-V042-009 — public repository had no actual license grant:** the previous license-options note was advisory only. The repository now includes a real Apache-2.0 license grant and copyright attribution requested for **Kafalah**.
- **BUG-V042-010 — ambiguous compensation could fork under a second key:** a caller could supply a different compensation key while the canonical compensation was still unresolved, risking duplicate cancellation. Runtime now enforces one canonical compensation key per source Effect, and both reference sandboxes reject a second compensation key for the same external source.
- **BUG-V042-011 — in-memory sandbox direct stable-key collision was too permissive:** repeated forward execution with the same effect key but a different payload now fails instead of silently returning the first record.
- **BUG-V042-012 — installable package version drift:** `pyproject.toml` declared `0.4.2a0` while `a2eo.__version__` still reported `0.0.2`. The package and release metadata now agree and the release check enforces it.
- **BUG-V042-013 — wheel built successfully but could not run the Quickstart outside the repository:** runtime schema loading used a repository-relative path while normative JSON Schemas were absent from the installed wheel. Root `schemas/` are now packaged directly as `a2eo.schemas` resources and wheel verification checks the complete schema payload.

## Verification target / 验证目标

- **85 Core**
- **51 Enterprise Interop**
- **34 Integration**
- **170 tests total**

Final execution evidence is recorded in `reports/v0.4.2-alpha-open-source-hardening-verification-zh-en.md` after packaging verification.

## Open-source package metadata / 开源包元数据

The Python distribution metadata now uses project name `a2eo`, version `0.4.2a0`, Apache-2.0 metadata and author identifier `Kafalah`. Registry-name availability is **not** claimed by this release; publication to any package registry remains a separate release action.

## Claim boundary unchanged / 声明边界不放大

Implemented/tested AIP scope remains the documented official `ACPs-spec-AIP-v02.01` Direct RPC exact subset. Full Streaming, Notification, Group/MQ, official SDK parity, official vectors and certification remain **Not Verified**.

Real SAP/用友/金蝶/other ERP/WMS/TMS compatibility, production CAI/mTLS/OIDC/IAM, production HA, immutable enterprise audit storage and enterprise-grade security certification remain **Not Verified / not implemented as production claims**.

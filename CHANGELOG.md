# Changelog

## v0.4.5-alpha

- Establish a complete Chinese-first documentation path under `docs/zh-CN/` (00–13).
- Add `a2eo doctor` and zero-external-dependency `a2eo cn-quickstart`.
- Add AIP Trust Context v2: verified AIP identity -> server-side delegation -> concrete authorization -> durable Effect evidence.
- Persist `execution_context` and context hash with Effect reservations.
- Fail closed when the same effect key is replayed under a different authority context.
- Keep MCP/A2A as compatibility bindings and retain the ERPNext real-system reference.
- Add cross-platform Python release gate.
- Verification target: 88 Core + 87 Enterprise Interop + 34 Integration = 209 tests.

## v0.4.4-alpha

### Added
- China-first documentation with English companion entry points.
- ACPs v2.1.0 AIP Trust Context projection (AIC/senderId, A2EO experimental CAI reference URI (not an ACPs-standardized URI), trusted ACS provenance, channel audit metadata).
- Real ERPNext Purchase Order reference Connector and response-loss reconciliation demo.
- 21 new Enterprise Interop tests covering AIP trust and ERPNext failure semantics.

### Changed
- AIP is the primary China-facing binding; MCP/A2A remain compatible peer bindings.
- AIP ecosystem release `2.1.0` and interaction wire version `02.01` are explicitly separated.
- Public release baseline advances to 85 Core + 72 Enterprise Interop + 34 Integration = 191 tests.

### Safety boundaries
- AIP skills/capabilities remain descriptive and never grant enterprise authority.
- ERPNext lookup does not imply retry safety; server-side unique effect-key guarantee is explicit opt-in.
- v0.4.4 does not claim official AIP/GB-Z certification, full Group/MQ SDK, CAI issuance, production IAM, or vendor certification.

## v0.4.3-alpha

### Added
- Dedicated Chinese and English introduction manuals and role-based Handbook reading paths.
- Current v0.4.3 release manifest with explicit implementation/profile version semantics.
- Reproducible publication-tree audit and explicit sdist verifier.

### Changed
- Publication implementation version advanced to `0.4.3a0`; safety/profile semantics remain intentionally unchanged.
- Current architecture, compatibility matrix, quickstart and manuals were reorganized for external comprehension and release readiness.
- Release evidence is regenerated from the v0.4.3 tree; obsolete raw v0.4.2 build/gate logs are not reused as current evidence.
- Hosted/distributed public version metadata is aligned to v0.4.3; packaging license metadata moved to current SPDX/PEP 639 form.
- Release Integrity validates wheel + sdist and the publication workflow uses current artifact-action major lines.

### Verification target
- Core 85, Enterprise Interop 51, Integration 34; total baseline 170.
- Claim boundary remains Experimental Public Alpha; no production/vendor/certification expansion.

## v0.4.2-alpha

### Public release closure
- Reworked the README and Quickstart for a 30-second explanation and 5-minute runnable path.
- Added `ROADMAP.md`, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, structured Issue Forms, PR template, CODEOWNERS and Dependabot configuration.
- Added PyPI Trusted Publishing workflow using GitHub OIDC with an isolated publish job and no long-lived PyPI token.
- Added canonical project URLs and the `a2eo` console entry point; repaired the package `__version__` drift to `0.4.2a0`.
- Packaged the normative root `schemas/` directly as `a2eo.schemas` resources so installed wheels can execute without a repository checkout.
- Added a public-release operations guide for GitHub/PyPI settings that cannot be encoded solely in Git.

### Added
- Apache-2.0 public licensing surface (`LICENSE`, `NOTICE`, `COPYRIGHT`) with copyright owner identifier Kafalah.
- Compensation-as-an-Effect with independent stable key, recovery contract, reconciliation and external crash-window validation.
- Durable manual exceptional-resolution state and `UNRESOLVED` effect truth state.
- v0.4.2 conformance invariants, validation pack, contributor/governance docs and publication structure baseline.

### Fixed
- Public CI now runs Enterprise Interop instead of allowing Core+Integration-only green builds.
- Release driver/count metadata no longer carries stale 85/27/24 = 136 values.
- Compensation no longer inherits forward retry safety or assumes rollback on transport failure.
- `ABORT_UNRESOLVED` no longer rewrites unknown external truth as `FAILED`.
- Completed compensation replay rejects changed compensation key/reason/payload intent.
- Ambiguous compensation cannot fork under an alternate compensation key; reference sandboxes also enforce one compensation per external source.
- In-memory stable-key execution rejects same key with a different payload.
- Repaired package version drift (`0.0.2` vs `0.4.2a0`) and made release consistency enforce package/metadata agreement.
- Repaired wheel runtime schema discovery: installed distributions now carry the complete normative JSON Schema payload as `a2eo.schemas` resources.

### Verification target
- Core 85, Enterprise Interop 51, Integration 34; total baseline 170.
- AIP exact-wire claim boundary remains v02.01 Direct RPC exact subset only.

## v0.4.1-alpha

### Added
- Per-operation Connector safety contracts and machine-readable v0.4.1 contract schema.
- Strong `not_found_proves_no_effect` reconciliation guarantee.
- Canonical live Enterprise Connector SPI execution path.
- Trusted manual intervention/resolution contract with authenticated operator authority, tenant/action checks and evidence reference.
- HTTP Enterprise Connector transport and persistent external sandbox for crash-window testing.
- Bounded isolated gate runner and release consistency check.

### Fixed
- Prevented connector-wide capability bleed across operations.
- Prevented weak/eventually-consistent `NOT_FOUND` from authorizing non-idempotent replay.
- Structured definitive rejection no longer remains incorrectly `RESERVED`, and stale workers cannot finalize that rejection after lease loss.
- Manual ambiguous-effect resolution no longer accepts a plain operator-id claim as authority.
- Direct Python Connector descriptors now enforce the same version/system/field boundary as the machine contract.
- Integration gate can no longer wait forever without an outer suite timeout.
- Distributed integration service startup is bounded but less flaky under load, and failed constructors no longer leak orphan child services.
- Repaired v0.4 release metadata drift (27 Enterprise Interop / 136 total).

### Verification
- Core 85, Enterprise Interop 42, Integration 29; total baseline 156.
- AIP exact-wire claim boundary unchanged: v02.01 Direct RPC exact subset only.

## v0.4.0-alpha

### Added
- Official AIP v02.01 direct-RPC exact subset validator/builder.
- AIP trusted-AIC to Delegation mapping.
- Enterprise Connector SPI and Python SDK base.
- ERP/WMS/TMS vendor-neutral sandbox connectors.
- Shadow Mode and connector-aware reconciliation runtime.
- Enterprise Interop conformance invariants and 27-test isolated gate.

### Fixed
- Delegated execution no longer hard-codes downstream replay safety; ConnectorCapabilities now control ambiguous RESERVED replay.
- Distributed integration child services no longer use unread stdout/stderr pipes, removing a captured-run stall risk.

### Verification
- Core 85, Enterprise Interop 27, Integration 24; total baseline 136.
- Full AIP conformance remains explicitly Not Verified.

## v0.3.0-alpha

### Added
- Trusted delegation registry and evaluation (`delegation_ref`).
- Cross-tenant, subject, action, resource, monetary, expiry and revocation checks.
- ERP/TMS Connector Contract and connector safety capability model.
- Stable-key fake procurement/transport connectors for reference tests.
- Reconciliation engine for uncertain `RESERVED` side effects.
- Composed delegated execution path: delegation → effect ledger → deterministic connector.
- Delegation and connector/reconciliation normative invariants.
- AIP official architecture mapping artifact based on current OpenAtom/AtomGit public official material.
- Complete in-repository bilingual manual set under `docs/manuals/` plus `HANDBOOK.md`.
- 23 new gating tests (delegation, connector contract, reconciliation, delegated execution).

### Changed
- Core Profile advanced to v0.3.0-alpha.
- Python package includes `governance` and `connectors` modules.
- Release gate target increased from 86 to 109 tests.
- Project version advanced to `0.3.0a0`.

### Governance / safety
- No Agent-carried grant body is accepted as trusted authority; only server-resolved references are authoritative.
- Unknown external side-effect outcomes remain unknown until reconciled; no blind replay.
- Vendor-specific connector details remain outside the Core Profile.

## v0.2.0-alpha
See repository history / prior release package.

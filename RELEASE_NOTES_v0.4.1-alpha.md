# A2EO v0.4.1-alpha Release Notes

## Theme

Enterprise safety and Connector Contract hardening. This is still an experimental alpha and makes no production/vendor/certification claim.

## Added

- Per-operation Connector recovery contracts.
- `not_found_proves_no_effect` strong absence guarantee for safe recovery of non-idempotent operations.
- Canonical live Enterprise Connector execution path.
- Trusted manual intervention + evidence-based resolution API for ambiguous `RESERVED` effects, with tenant/action/authentication-context checks.
- HTTP Enterprise Connector SDK transport with no hidden mutation retry.
- External persistent ERP sandbox process for timeout/response-loss/crash-window validation.
- Isolated gate runner with per-suite timeout and process-group cleanup.
- Release consistency machine check.

## Fixed

- **BUG-V041-001 — Capability bleed across operations:** v0.4 could attach one recovery-capability set to an entire connector. v0.4.1 resolves safety by concrete operation.
- **BUG-V041-002 — Weak NOT_FOUND semantics:** lookup support alone did not state whether absence was authoritative. v0.4.1 requires an explicit strong guarantee before non-idempotent automatic retry.
- **BUG-V041-003 — Deterministic rejection became ambiguity:** connector `REJECTED` previously flowed through an exception path that left `RESERVED`. A proven no-effect rejection now closes the effect as `FAILED`; transport uncertainty still remains `RESERVED`.
- **BUG-V041-004 — Unbounded integration-gate hang risk:** the shell integration gate had no outer suite timeout. v0.4.1 adds bounded isolated runners and process-tree cleanup.
- **BUG-V041-005 — Stale worker could finalize a definitive rejection:** the new no-effect rejection path initially lacked the post-call lease recheck used by successful mutations. It now re-validates fencing before writing `FAILED`; a stale worker leaves the Effect `RESERVED` for the recovery owner.
- **BUG-V041-006 — Human operator identity was only a string claim:** ambiguous-effect resolution now requires `TrustedHumanAuthority` from the trusted control plane and validates tenant, explicit resolution permission, and authentication context.
- **BUG-V041-007 — Python Descriptor validation could drift from JSON Contract:** direct Python descriptors and SDK-loaded machine contracts now reject unsupported contract versions, unknown system types and undeclared fields consistently.
- **BUG-V041-008 — Integration service startup flake could leak an orphan process:** distributed test services used a fixed 5-second readiness window and construction failures happened before the process entered the normal cleanup list. Readiness is now bounded but load-tolerant, detects early child exit, preserves the last health error, and cleans the child immediately on constructor failure.
- **Release integrity drift:** v0.4 notes/changelog corrected from 26→27 Enterprise Interop and 135→136 total.

## Verification

- 85 Core
- 42 Enterprise Interop
- 29 Integration
- **156 tests total**

See `reports/v0.4.1-alpha-enterprise-safety-verification-zh-en.md` for the exact final run.

## Still Not Verified

Full AIP wire-level conformance/certification; production trusted transport identity; real vendor ERP/WMS/TMS compatibility; production HA; external immutable audit storage; real enterprise PoC evidence.

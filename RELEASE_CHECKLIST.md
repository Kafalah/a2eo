# v0.4.4-alpha Release Checklist / 发布检查

## Identity / metadata
- [x] Release identity is `v0.4.4-alpha`; Python distribution version is `0.4.4a0`.
- [x] Profile compatibility remains independently versioned as `0.2.0-alpha`.
- [x] Hosted / A2A / MCP / distributed metadata reports the v0.4.4 implementation version.
- [x] Apache-2.0 / Copyright 2026 Kafalah publication surface retained.

## China-first onboarding
- [x] `README.md` is Chinese-first.
- [x] `README.en.md` is shipped.
- [x] Chinese Quickstart / concepts / AIP / ERPNext docs exist.
- [x] README explicitly states China-first, Global-compatible and avoids China-only framing.

## AIP boundary
- [x] ACPs release `2.1.0` and AIP interaction protocol `02.01` are distinct fields.
- [x] Authenticated AIC must equal wire `senderId`.
- [x] CAI URI / trusted ACS projection is fail-closed.
- [x] Direct well-known ACS is not treated as trusted identity metadata by default.
- [x] ACS skills/capabilities do not become enterprise authorization.
- [x] Existing AIP v02.01 Direct RPC exact-wire subset remains covered.
- [x] No claim of full Group/MQ SDK, CAI issuance, Registry implementation or GB/Z 185 certification.

## ERPNext reality validation
- [x] Real REST Purchase Order create Connector exists.
- [x] Stable effect key is persisted in a configurable ERPNext field.
- [x] Response loss stays unknown/RESERVED.
- [x] Lookup can confirm a unique existing Purchase Order.
- [x] Duplicate lookup matches become UNKNOWN.
- [x] NOT_FOUND is not authoritative absence.
- [x] Stable automatic retry remains disabled unless server-side uniqueness is explicitly asserted.
- [x] No generic fake Purchase Order compensation claim.
- [x] Real response-loss fault-injection demo ships.

## Gates / release integrity
- [x] **85 Core** tests pass on the final v0.4.4 tree.
- [x] **72 Enterprise Interop** tests pass on the final v0.4.4 tree.
- [x] **34 Integration** tests pass on the final v0.4.4 tree.
- [x] **191 tests** total verified.
- [x] Release consistency passes.
- [x] Publication-tree audit passes.
- [x] Wheel and sdist build/verify pass.

The unchecked verification items are changed to `[x]` only from freshly generated v0.4.4 evidence.

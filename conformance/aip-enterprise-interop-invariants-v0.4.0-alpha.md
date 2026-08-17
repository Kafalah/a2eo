# AIP Enterprise Interop Invariants v0.4.0-alpha

- **INV-AIP-001 Exact Direct RPC Method** — v0.4 direct RPC request method MUST be `rpc` and carry `params.command`.
- **INV-AIP-002 Exact Task Types** — TaskCommand/TaskResult type discriminators and command/state enums MUST match the official v02.01 subset implemented by this release.
- **INV-AIP-003 Product Data Items** — Product `dataItems` is required in the implemented official subset.
- **INV-AIP-004 Session Stays Local** — A2EO does not serialize a Session object as the direct message payload; only `sessionId` is part of Message.
- **INV-AIP-005 Wire Identity Is Not Authority** — `senderId` MUST equal the trusted authenticated AIC before it can be mapped to an A2EO delegation subject.
- **INV-AIP-006 Delegation Still Applies** — successful AIP authentication MUST NOT bypass A2EO tenant/action/resource/monetary/expiry/revocation delegation checks.

Machine tests: `tests/test_aip_wire_v0201.py`, `tests/test_aip_identity_mapping.py`.

Status: exact **subset** only; this invariant family is not an official AIP conformance suite.

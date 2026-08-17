# Enterprise Connector Invariants v0.4.0-alpha

- **INV-CON-004 Explicit Recovery Capability** — A mutating connector MUST explicitly declare `ConnectorCapabilities`; the runtime MUST NOT assume stable replay safety.
- **INV-CON-005 No Blind RESERVED Replay** — A replayed `RESERVED` effect MUST NOT be re-issued when stable idempotency is not proven.
- **INV-CON-006 Capability Honesty** — If a connector declares lookup/compensation/dry-run support but does not implement it, the SDK MUST fail closed.
- **INV-CON-007 Operation Scope** — A connector MUST reject operations outside its descriptor.
- **INV-CON-008 Shadow Non-Mutation** — Shadow Mode MUST NOT call live `execute()`; no dry-run capability means proposal-only evidence.
- **INV-CON-009 Reconciliation by Capability** — no lookup => manual review; FOUND confirms; NOT_FOUND only allows retry when stable-key replay is declared; UNKNOWN remains manual review.

Machine tests: `tests/test_connector_spi_v04.py`, `tests/test_enterprise_runtime_v04.py`, `tests/test_connector_replay_regression_v04.py`.

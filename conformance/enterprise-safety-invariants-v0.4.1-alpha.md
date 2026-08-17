# Enterprise Safety Invariants v0.4.1-alpha

1. **MUST-ES-041-01 — Operation-local recovery guarantees.** A recovery guarantee for one connector operation MUST NOT authorize replay/reconciliation behavior for another operation.
2. **MUST-ES-041-02 — Response cannot grant replay authority.** Runtime replay safety MUST come from the trusted Connector Descriptor, never from connector response payload/`retry_safe` fields.
3. **MUST-ES-041-03 — Weak NOT_FOUND fails closed.** Lookup support alone MUST NOT make non-idempotent retry safe. Automatic retry after NOT_FOUND requires stable idempotency or an explicit guarantee that NOT_FOUND proves no effect.
4. **MUST-ES-041-04 — Transport uncertainty remains ambiguous.** Timeout, connection loss, HTTP error, invalid response or crash after invocation MUST leave external outcome unknown unless reconciled.
5. **MUST-ES-041-05 — Proven rejection may close no-effect state.** A structured `REJECTED` result is terminal only when the connector contract defines it as definitive no-effect.
6. **MUST-ES-041-06 — Human intervention is evidence based and authorized.** Manual resolution MUST use trusted authenticated operator authority, match the task tenant, authorize the explicit resolution action, and carry an evidence reference. A request-supplied operator-id claim or generic retry-safe boolean is insufficient.
7. **MUST-ES-041-07 — Manual absence does not silently replay.** Human-confirmed absence closes the ambiguous effect; a subsequent live mutation requires an explicit new workflow/business decision.
8. **MUST-ES-041-08 — Shadow has no live fallback.** Unsupported dry-run MUST remain proposal-only.
9. **MUST-ES-041-09 — Gate processes are bounded.** Isolated release suites MUST have an outer timeout and cleanup path so child services cannot hang release validation indefinitely.

10. **MUST-ES-041-10 — Descriptor validation is consistent.** Python SDK descriptors and machine-readable contracts MUST reject unsupported contract versions, unknown system types, missing operation contracts, and undeclared fields rather than silently widening the contract.
11. **MUST-ES-041-11 — Fencing applies to definitive rejection.** A worker that loses its lease during an external call MUST NOT finalize the Effect as `FAILED`, even when the connector later reports a definitive no-effect rejection.
12. **MUST-ES-041-12 — Failed test-service startup is cleaned up.** Integration harnesses that spawn external services MUST terminate a child if readiness fails before normal teardown registration; readiness waiting remains bounded and reports early process exit.

# Delegation Invariants v0.3.0-alpha / 委托授权不变量

Normative keywords **MUST / MUST NOT / SHOULD** are used intentionally.

- **DEL-001 Trusted resolution** — A mutating action carrying a `delegation_ref` MUST resolve the grant from a trusted authority/store. A grant body self-asserted by an Agent MUST NOT be treated as authority.
- **DEL-002 Tenant binding** — A delegation MUST NOT be usable across tenants/organizations outside its issued trust domain.
- **DEL-003 Subject binding** — The delegate Agent identity MUST match the subject authorized by the grant.
- **DEL-004 Action scope** — The requested business action MUST be explicitly included in the grant.
- **DEL-005 Resource scope** — Resource constraints MUST be checked before execution.
- **DEL-006 Financial scope** — Amount/currency constraints MUST be checked by trusted policy, not by the delegated Agent.
- **DEL-007 Expiry** — Expired grants MUST fail closed.
- **DEL-008 Revocation** — Revoked grants MUST fail closed even if a caller still holds the old reference.
- **DEL-009 Auditability** — Authorization decisions SHOULD record the delegation reference and decision code, but SHOULD NOT expose credentials/secrets.

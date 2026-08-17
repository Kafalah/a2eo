# A2EO Compensation & Manual Resolution Invariants v0.4.2-alpha

**Copyright 2026 Kafalah — Apache-2.0**

Normative keywords **MUST**, **MUST NOT**, **SHOULD** and **MAY** are used in their ordinary conformance sense for this project alpha.

## Compensation-as-an-Effect

1. A real external compensation/cancellation **MUST** be represented by a durable Effect distinct from its source Effect.
2. The compensation Effect **MUST** be reserved before remote invocation and confirmed only after a confirmed remote outcome.
3. A transport error, timeout or invalid response after compensation invocation **MUST NOT** be treated as proof that compensation did not occur.
4. The source Effect **MUST NOT** become `COMPENSATED` until the compensation Effect is `COMPLETED`.
5. A stable forward-mutation idempotency guarantee **MUST NOT** be inherited as a compensation idempotency guarantee.
6. Compensation lookup and authoritative absence semantics **MUST** be declared independently from forward lookup semantics.
7. Weak/eventually-consistent compensation `NOT_FOUND` **MUST NOT** prove no compensation effect.
8. A stale worker **MUST NOT** finalize a compensation Effect or its source after losing lease/fencing ownership.
9. Each source Effect **MUST** have exactly one canonical compensation Effect key; alternate-key forking **MUST** be rejected before remote invocation.
10. A replay against an already completed compensation **MUST** match the recorded compensation key and request intent; changed reason/payload/key **MUST** be rejected.

## Manual exceptional resolution

11. Manual intervention for an ambiguous Effect **MUST** be durable and **SHOULD** be idempotent while OPEN.
12. Manual resolution **MUST** require trusted human authority, tenant/trust-domain match, explicit permission, authentication context and evidence.
13. `ABORT_UNRESOLVED` **MUST** preserve the truth that the external outcome is unknown and therefore **MUST** produce `UNRESOLVED`, not `FAILED`.
14. An `UNRESOLVED` Effect **MUST NOT** be automatically replayed.
15. A late response **MUST NOT** silently overwrite a resolved manual state.

## Release integrity

16. Public CI **MUST** run Core, Enterprise Interop and Integration gates explicitly.
17. Release gate counts **MUST** match the current conformance manifest and release documentation.
18. Public project-original material in the current repository **MUST** carry the declared Apache-2.0 release metadata and copyright attribution for Kafalah.

## Machine mapping

- `tests/test_compensation_effect_v042.py`
- `tests/test_external_compensation_v042.py`
- `tests/test_manual_control_v041.py`
- `tests/test_release_consistency_v042.py`

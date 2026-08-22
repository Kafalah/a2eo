# AIP Trust Context v2 invariants — v0.4.5-alpha final security revision

Status: Experimental Alpha. These are **A2EO project invariants**, not official AIP/ACPs certification criteria.

## Identity projection

1. A2EO consumes an upstream verified AIC; it does not issue or independently certify AIC/CAI.
2. AIP wire `senderId` MUST equal the upstream authenticated AIC.
3. ACPs AIA defines CAI as the **Certificate of Agent Identity** used in identity authentication. ACPs v02.01 does not define an `acps://` CAI URI scheme. If A2EO carries `cai_uri`, it is an optional **A2EO experimental reference** using `a2eo-cai://{AIC}` and MUST NOT be represented as an ACPs-standardized field.
4. Security-relevant ACS metadata MUST come from the configured trusted Registry / Discovery path and MUST be active.

## Canonical Operation / tenant boundary

5. One concrete mutation MUST be represented as a single `CanonicalOperation` containing task, tenant, action, resource, monetary policy dimensions and the **exact Connector payload**.
6. Authorization MUST evaluate that same Canonical Operation; the Effect request MUST persist that Canonical Operation; the Connector MUST receive its embedded payload. Authorization inputs and the real mutation payload MUST NOT be independently mutable.
7. `Task tenant == Authority/Canonical Operation tenant == Delegation tenant` MUST hold. A mismatch fails closed before external invocation.
8. Monetary amount MUST be finite and non-negative. When amount is present, currency MUST be a three-letter code; top-level `payload.amount` / `payload.currency`, when present, MUST match the authorized amount/currency.

## Capability / authority boundary

9. ACS skills/capabilities are advisory metadata and MUST NOT become enterprise authority.
10. Enterprise authority MUST be resolved from trusted A2EO server-side delegation/policy state using a reference, not from a self-asserted message-carried grant.
11. Tenant, action, resource, amount, currency and expiry constraints MUST be evaluated for the Canonical Operation.

## Execution / evidence binding

12. Verified AIP identity, Canonical Operation and the resulting enterprise authorization decision MUST be projected into a sanitized Effect execution context.
13. Authorization evidence and the persisted Canonical Operation MUST carry the same `canonical_operation_hash` / `operation_hash` binding.
14. A denied authorization MUST NOT reserve or invoke the external business mutation.
15. Reuse of the same stable effect key with a different request or execution/authority context MUST fail closed.
16. An authority-bound Effect MUST NOT be replayed with `execution_context=None`; context downgrade is a conflict, not a compatibility fallback.
17. Audit/effect evidence MUST NOT contain private keys, access tokens, client secrets or equivalent credential material.
18. `acps_release=2.1.0` and AIP interaction `protocol_version=02.01` MUST remain separately represented.

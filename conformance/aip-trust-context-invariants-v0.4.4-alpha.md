# AIP Trust Context invariants — v0.4.4-alpha

1. A2EO MUST NOT accept an unverified AIP identity as an enterprise principal.
2. AIP wire `senderId` MUST equal the authenticated AIC exactly.
3. If the optional A2EO experimental CAI reference URI is supplied, it MUST bind to the same AIC; ACPs does not define this URI scheme.
4. Trusted ACS identity projection MUST originate from Registry / Discovery, be active, and match the authenticated AIC.
5. Direct well-known ACS retrieval MUST NOT be promoted to trusted identity metadata by default.
6. ACS skills/capabilities MUST NOT grant A2EO enterprise authority.
7. Enterprise authorization MUST resolve from trusted server-side delegation/policy.
8. ACPs ecosystem release (`2.1.0`) and AIP interaction protocol (`02.01`) MUST remain separate version axes.
9. Recording group/hybrid/MQ channel metadata MUST NOT be represented as complete AIP Group/MQ wire conformance.
10. Audit projection MUST exclude credentials, private keys and certificate bodies.

Executable evidence: `tests/test_aip_trust_context_v044.py`.

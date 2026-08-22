# AIP Binding — v0.4.4-alpha

**Status:** AIP v02.01 Direct RPC exact subset + ACPs v2.1.0 Trust Context integration. Full AIP conformance/certification is **not** claimed.

## Two separate surfaces

1. `wire_v0201.py` — exact interaction-wire subset: Message, TaskCommand, TaskResult, TaskStatus, Product, DataItem and JSON-RPC `rpc` request/response.
2. `trust.py` — consumes already-verified AIP trust evidence (AIC / optional CAI URI / trusted ACS provenance / channel metadata) and projects it into an A2EO principal, delegation subject and credential-free audit evidence.

The ecosystem release and wire specification versions are deliberately separate:

```text
ACPs ecosystem release: 2.1.0
AIP interaction spec:   ACPs-spec-AIP-v02.01
```

## Security boundary

- A2EO does not issue or verify CAI certificates itself.
- `authenticated_aic` must come from a trusted upstream AIP identity/transport boundary.
- wire `senderId` must equal that authenticated AIC exactly.
- an optional CAI URI must carry the same AIC.
- ACS is trusted only when supplied by Registry / Discovery; direct well-known ACS is advisory by default.
- ACS skills/capabilities are descriptive and never become enterprise authorization.
- A2EO still resolves a trusted server-side Delegation / Policy for the concrete business operation.

## Claim boundary

Trust Context may record `direct-rpc`, `group`, `hybrid` or `mq-inbox` channel evidence, but the exact wire conformance claim remains the existing Direct RPC subset. v0.4.4 does not claim a complete Group/MQ SDK, AIP Registry, CAI issuance, GB/Z 185 certification or official AIP certification.

# Security & Delegation / 安全与委托授权

## Why delegation exists / 为什么需要委托

Cross-enterprise Agent collaboration must answer more than “who is this Agent?”. It must also answer: **who does it represent, what action is allowed, on which resource, under what monetary/time boundary, and whether the authority is still valid?**

A2EO therefore treats authentication, delegation, authorization and policy as separate layers.

```text
Agent carries delegation_ref=grant-123
             |
             v
Trusted Resolver / enterprise identity boundary
             |
             v
subject + action + resource + amount + currency + expiry + revocation
             |
             v
Authorization / Policy -> ALLOW or DENY
```

Never trust an Agent-carried grant body such as `{ "max_amount": 1000000 }` as authority. A wire claim is not automatically a trusted identity, and authentication is not authorization.

## Execution rule / 执行规则

Only after trusted identity/delegation resolution, authorization, policy and any required human approval may deterministic execution reach a mutating Connector.

## Current boundary / 当前边界

The repository implements trusted reference delegation semantics and AIP identity mapping checks, but does not claim Production CAI/mTLS/OIDC/IAM integration.

Normative rules: `conformance/delegation-invariants-v0.3.0-alpha.md`. Security reporting and deployment limits: `SECURITY.md`.

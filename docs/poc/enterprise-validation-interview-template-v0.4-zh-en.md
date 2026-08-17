# Enterprise Validation Interview / PoC Input v0.4
# 企业验证访谈与 PoC 输入模板

This template is for a real ERP/WMS/TMS owner, security team and business process owner. It is not a sales questionnaire; its job is to discover which A2EO assumptions survive contact with the enterprise system.

## A. Business effect / 业务副作用

1. Which exact action is being validated? / 本次要验证的真实动作是什么？
   - purchase order create / cancel
   - inventory reserve / release
   - transport booking / cancel
   - goods receipt record
2. What business object uniquely identifies that action in the existing system?
3. What human approval exists today, and at what point is it irrevocable?
4. Which outcomes are business rejection vs system failure?

## B. Idempotency & crash recovery / 幂等与崩溃恢复

1. Can the API accept a caller-provided stable idempotency/effect key?
2. What happens if the same key is retried after a timeout?
3. Can the system query the result later by that same key or another deterministic correlation field?
4. Can a successful external action exist while the caller receives a timeout/connection reset?
5. How long is lookup history retained?

Record the Connector capabilities explicitly:

```text
supports_stable_idempotency_key = ?
supports_lookup_by_effect_key   = ?
supports_compensation           = ?
supports_dry_run                = ?
```

Unknown answers are **false/unproven for automation** until verified.

## C. Compensation / 补偿

1. What is the real semantic compensation action?
2. Is compensation always allowed, conditionally allowed, or impossible after a business milestone?
3. Does compensation require separate approval?
4. What evidence proves compensation succeeded?

## D. Identity & delegation / 身份与委托

1. What system establishes workload/Agent identity?
2. Can authenticated AIC/enterprise identity be bound to a stable principal?
3. Who issues delegation and who can revoke it?
4. Which resource, action, amount, currency and expiry constraints must be enforced outside the Agent message?

## E. Shadow Mode / 影子模式

For the first PoC, capture for every proposed action:

```text
Agent proposed action
Policy decision
Shadow/dry-run result
Human or existing-system decision
Difference / reason
Evidence reference
```

No live mutation is required to complete the first validation phase.

## F. Exit criteria / 退出标准

Before moving from Shadow → Approval-required execution, require evidence that:

- identity/delegation boundary is defined;
- ambiguous side-effect recovery behavior is verified;
- no blind retry path exists;
- approval rules are deterministic;
- audit/evidence is sufficient to explain each proposed action;
- operational owners accept the rollback/compensation limitations.

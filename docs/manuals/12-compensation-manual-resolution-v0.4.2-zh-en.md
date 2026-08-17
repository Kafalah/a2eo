# v0.4.2 Compensation-as-an-Effect & Manual Exceptional Resolution
# v0.4.2 补偿副作用与人工异常处置

**Copyright 2026 Kafalah — Apache-2.0**

## 1. Why compensation is not rollback / 为什么补偿不是数据库回滚

A cancellation such as `cancel_purchase_order` crosses an enterprise-system boundary. If the ERP commits the cancellation but the HTTP response is lost, the local runtime cannot infer that nothing happened. Compensation therefore has the same uncertainty window as the original mutation.

`cancel_purchase_order` 等撤销操作跨越真实企业系统边界。如果 ERP 已成功撤销，但 HTTP 响应丢失，本地 Runtime 不能据此推断“没有发生任何事情”。因此补偿本身也必须拥有与正向 mutation 相同级别的副作用安全语义。

Canonical flow:

```text
Source Effect: COMPLETED
        |
        v
Compensation Effect Key (stable)
        |
     RESERVE
        |
      INVOKE
        |
  +-----+-------------------+
  |                         |
confirmed                 ambiguous
  |                         |
CONFIRM              keep RESERVED
  |                         |
project source         lookup/reconcile
as COMPENSATED              |
                       safe proof?
                       /        \
                     yes         no
                      |           |
                 continue     MANUAL
```

The source Effect becomes `COMPENSATED` **only after the compensation child Effect is confirmed**.

## 2. Independent compensation contract / 独立补偿契约

Forward and compensation guarantees are independent:

- `supports_stable_idempotency_key`
- `supports_lookup_by_effect_key`
- `not_found_proves_no_effect`

are forward-mutation guarantees.

Compensation uses its own:

- `compensation_supports_stable_idempotency_key`
- `compensation_supports_lookup_by_effect_key`
- `compensation_not_found_proves_no_effect`

`supports_compensation=true` only means an operation exists. It does **not** mean a lost compensation response may be retried blindly.

One source Effect has one canonical compensation Effect key (`<source-effect-key>::compensation`). Supplying a different key is rejected before remote invocation so an ambiguous cancellation cannot be forked into a second side effect. / 每个源 Effect 只有一个规范化补偿 key，禁止在 UNKNOWN/RESERVED 窗口换 key 重新发起补偿。

## 3. Crash-window behavior / 崩溃窗口行为

### Remote committed, response lost

Child compensation Effect stays `RESERVED`. If compensation lookup later returns `FOUND`, the runtime confirms the child and then projects the source Effect to `COMPENSATED` without invoking the remote operation again.

### Timeout after commit

Same rule. A client timeout is transport uncertainty, not rollback evidence.

### NOT_FOUND

- Strong `compensation_not_found_proves_no_effect=true`: absence may authorize the contract-defined retry path.
- Weak/eventually-consistent NOT_FOUND: manual exceptional resolution.
- No lookup: manual exceptional resolution.

### Stale worker

A worker that loses lease/fencing ownership while the remote compensation call is in flight cannot finalize the child or source state.

## 4. Durable manual intervention / 持久化人工异常处置

Manual intervention is an exception path, not normal approval bureaucracy. A persisted intervention records:

- why automation stopped;
- known facts;
- unknown facts;
- external evidence available;
- prohibited automatic action;
- allowed resolutions;
- trusted resolution evidence and authority.

Opening the same unresolved intervention repeatedly is idempotent: it returns the existing OPEN intervention instead of creating duplicate operator work.

## 5. Resolution semantics / 人工处置语义

- `EXTERNAL_EFFECT_FOUND` -> external effect is proven present; local Effect may be completed from evidence.
- `EXTERNAL_EFFECT_NOT_FOUND_ABORT` -> trusted evidence asserts no effect; local Effect may close as `FAILED`/known no-effect.
- `ABORT_UNRESOLVED` -> operator stops automatic recovery **without claiming external truth**; Effect becomes `UNRESOLVED`.

`ABORT_UNRESOLVED` must never be converted to `FAILED`, because that would turn “we still do not know” into “we know it failed”.

## 6. Late responses / 迟到响应

A late remote response cannot simply overwrite a manually resolved state. The durable Effect/intervention state remains the source for conflict detection and audit. Reopening/overriding a resolved exceptional state requires an explicit trusted control-plane action in a future policy extension; this alpha does not silently auto-reopen it.

## 7. Validation / 验证

v0.4.2 adds machine tests for:

- first-class compensation Effect;
- stable-key duplicate suppression;
- changed-intent replay rejection;
- no forward-to-compensation capability bleed;
- response loss after compensation commit;
- timeout after compensation commit;
- compensation lookup FOUND;
- weak NOT_FOUND;
- no lookup -> durable manual intervention;
- stale worker fencing;
- durable/idempotent manual intervention;
- `UNRESOLVED` truth preservation.

See `tests/test_compensation_effect_v042.py` and `tests/test_external_compensation_v042.py`.

# Execution Safety Model / 执行安全模型

## 1. Two different reliability problems / 两种不同的可靠性问题

**Task reliability / 任务可靠性** answers: “Which worker is allowed to continue this task?” It uses Lease + Heartbeat + Fencing Token.

**Transaction reliability / 交易副作用可靠性** answers: “Did the ERP/TMS already create something?” It uses a Side-effect Ledger, a stable effect key, downstream idempotency where available, and explicit compensation.

The two MUST NOT be treated as the same problem. / 两者不得混为一谈。

## 2. Crash ambiguity / 崩溃不确定性

Dangerous window:

```text
reserve effect locally
        ↓
call ERP: create PO
        ↓
ERP creates PO
        ↓
worker crashes before local completion record
```

After recovery the local record is only `RESERVED`. That does **not** prove the PO was not created. A2EO therefore fails closed unless the downstream accepts the same stable idempotency key and guarantees deduplication.

## 3. Fencing / 栅栏

```text
Worker A token=7 ── lease expires
                       ↓
Worker B token=8 ── takes ownership

Worker A wakes up later → token 7 is stale → cannot commit
```

The reference implementation checks ownership before and after remote calls. Fencing protects local state ownership; it does not magically cancel an already-issued remote business side effect.

## 4. Compensation / 补偿

Cancellation and compensation are not synonyms. / 取消与补偿不是同义词。

- Cancel: stop something that has not irrevocably happened.
- Compensation: create a new business action to offset an already completed action (for example cancel a booking, release a reservation, issue a reversal).

A compensation action can itself fail and MUST be audited.

## 5. Current alpha boundary / 当前 Alpha 边界

The project provides the reliability substrate and conformance tests. It does **not** yet execute a real PO or transport booking. A real connector MUST demonstrate downstream idempotency/reconciliation behavior before automatic side-effect replay is enabled.

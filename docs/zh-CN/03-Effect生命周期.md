# 03｜Effect 生命周期

一次安全企业副作用建议按下面理解：

```text
Operation
  ↓
Identity / Delegation / Authorization
  ↓
Stable effect_key
  ↓
RESERVE
  ↓
INVOKE Connector
  ├─ 明确成功 → COMPLETED
  ├─ 明确拒绝且能证明未发生 → FAILED
  └─ timeout / 断线 / 5xx / Worker崩溃 → 保持 RESERVED（未知）
                                              ↓
                                        RECONCILE
                                  ┌───────────┼───────────┐
                                FOUND      NOT_FOUND     UNKNOWN
                                  ↓            ↓            ↓
                              确认结果    仅在强证明下   人工/继续调查
                                         才考虑重放
```

## 为什么先 RESERVE

如果先调用 ERP、后写本地数据库，Worker 可能在 ERP commit 后、本地记账前崩溃。恢复 Worker 会以为从未执行并再次调用。先 RESERVE 将“这次意图已经进入副作用窗口”持久化。

## v0.4.5 新增：执行上下文绑定

Effect Reservation 可以同时持久化 `execution_context`。对于 AIP 入口，它至少包含：可信 Agent 主体、AIP 通道、委托引用、委托签发主体、本次 action/resource/amount、授权结果及 Evidence Hash。

同一个 `effect_key` 若请求内容不同会冲突；v0.4.5 进一步规定：**授权执行上下文不同也冲突**。不能把旧 Effect 身份拿给另一个授权链使用。

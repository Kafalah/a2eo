# Connector 一致性与 Failure Matrix

Connector 一致性用于验证一个外部系统接入后，A2EO 的
Effect、对账、重放和补偿规则是否仍然成立。

## Operation Contract

每个写 operation 都需要独立声明能力。

主要能力包括：

``` text
supports_stable_idempotency_key
supports_lookup_by_effect_key
not_found_proves_no_effect
supports_compensation
supports_dry_run
supports_async_confirmation
supports_cancellation
external_reference_stable
```

补偿的幂等和查询能力需要单独声明。

## Guarantee Profile

A2EO 可以根据 operation contract 计算恢复能力等级。

`L0_MANUAL` 表示结果不确定时主要依赖人工处置。

`L1_RECONCILABLE` 表示可以按 Effect 查询外部结果。

`L2_REPLAY_SAFE` 表示外部系统对同一稳定 key 提供可验证的幂等保证。

`L3_RECOVERABLE` 表示在前述能力之外还提供明确的补偿能力。

等级描述的是某个 operation 的恢复条件，不是对 ERP 产品质量的评价。

## Failure Matrix

Reality Failure Matrix 包含 `CF-001` 到 `CF-020` 的故障场景。

它覆盖：

-   正常成功；
-   commit 前后 timeout；
-   commit 后响应丢失；
-   lookup FOUND；
-   弱 NOT_FOUND；
-   可作为强证据的 NOT_FOUND；
-   lookup UNKNOWN；
-   重复外部对象；
-   重复调用；
-   operation、授权和租户冲突；
-   execution context 降级；
-   外部 5xx；
-   网络中断；
-   无效 payload；
-   不支持补偿；
-   补偿部分失败；
-   人工处置。

机器可读定义位于
`conformance/reality-failure-matrix-v0.4.6-alpha.json`。

## Driver

`a2eo.conformance.ConnectorConformanceKit` 不规定故障注入技术。

Connector 测试可以使用 MockTransport、测试数据库、隔离沙箱、fault proxy
或受控 PoC 环境。

Driver 负责返回实际观察结果，Conformance Kit 负责与预期行为比较。

无法构造的场景必须明确标记为 skip。

## 判断原则

Connector 一致性遵循几个基本原则：

-   timeout 不能证明操作未发生。
-   弱 `NOT_FOUND` 不能证明操作未发生。
-   多个匹配对象不能任意选择一个。
-   客户端生成稳定 key 不代表服务端已经提供唯一约束。
-   补偿不是通用 rollback。

# Connector 一致性不变量

这些规则适用于 ERPNext、Odoo 和第三方 Connector。

## C1 UNKNOWN 不是 FAILURE

timeout、连接中断、写操作后的 5xx
和响应丢失都不能单独证明企业系统没有提交操作。

Connector 或运行时必须保持结果不确定，并进入对账或人工处置。

## C2 NOT_FOUND 的证据强度来自 Contract

`lookup()` 返回 `NOT_FOUND` 时，只有 operation contract 明确声明
`not_found_proves_no_effect=true`，才能把它作为 no-effect 的可靠证据。

否则它只表示当前查询没有找到。

## C3 稳定幂等必须有真实服务端保证

`supports_stable_idempotency_key=true` 只有在服务端唯一约束、原生幂等
key 或等价强保证存在时才能声明。

SDK 本地记录不能自动提供该能力。

## C4 重复外部对象保持不确定

同一个 effect key 查询到多个外部对象时，必须返回 `UNKNOWN`。

不能任意选择一个对象，也不能把这种情况当作已经去重。

## C5 Guarantee Profile 由能力派生

machine contract 中的 `guarantee_profiles` 必须根据
`operation_contracts` 计算。

读取外部 Contract 时应重新计算并校验，避免 Profile
被单独修改后提高恢复等级。

## C6 Compensation 不是 rollback

Connector 没有明确支持 compensation 时，应返回不支持。

补偿结果不确定时，应保持补偿 Effect 的不确定状态或进入人工处置。

## C7 未执行测试必须明确 skip

某个 Failure Matrix 场景无法在目标 Connector 环境构造时，Driver 应返回
skip。

未执行的测试不能记录为 pass。

## C8 使用统一故障向量

Connector 一致性使用 `CF-001` 到 `CF-020` 的 Reality Failure Matrix。

机器可读定义位于
`conformance/reality-failure-matrix-v0.4.6-alpha.json`。

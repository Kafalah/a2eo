# 企业执行安全不变量

## MUST-ES-041-01 Operation 独立保证

一个 Connector operation 的恢复能力 MUST NOT 自动授权另一个 operation
使用相同恢复方式。

## MUST-ES-041-02 响应不能提高重放权限

是否可以安全重放必须来自可信 Connector Descriptor。

Connector 响应中的 `retry_safe` 或类似字段不能自行提高权限。

## MUST-ES-041-03 弱 NOT_FOUND 不能授权重试

只支持 lookup 不代表非幂等重试安全。

自动重试需要稳定幂等，或者 Contract 明确证明 `NOT_FOUND` 代表
no-effect。

## MUST-ES-041-04 传输异常保持不确定

timeout、连接丢失、HTTP
错误、无效响应或调用后的进程故障，在没有对账证据时都必须保持外部结果不确定。

## MUST-ES-041-05 明确拒绝可以结束 no-effect 状态

只有 Connector Contract 能够确认 `REJECTED`
表示目标副作用没有发生时，才可以把它作为确定结果。

## MUST-ES-041-06 人工处置需要可信权限和证据

人工处置必须验证操作人员身份、租户、明确权限、认证上下文和 evidence
reference。

请求中自行填写的 operator id 或普通布尔字段不能替代这些条件。

## MUST-ES-041-07 人工确认未发生不自动重新执行

人工确认原 Effect 未发生后，后续真实写操作需要新的明确业务决定。

系统不能静默重放原操作。

## MUST-ES-041-08 Shadow Mode 不回退真实执行

不支持 dry run 时，Shadow Mode 必须保持 proposal-only。

## MUST-ES-041-09 测试进程必须有边界

需要启动外部测试服务的一致性流程必须设置超时和清理路径，避免子进程无限等待。

## MUST-ES-041-10 Descriptor 验证保持严格

SDK Descriptor 和机器可读 Contract 必须拒绝不支持的 contract
version、未知 system type、缺失 operation contract 和未声明字段。

## MUST-ES-041-11 Fencing 同样约束明确拒绝

Worker 在外部调用期间失去 lease 后，即使 Connector 返回明确 no-effect
rejection，也 MUST NOT 由该旧 Worker 提交最终 `FAILED`。

## MUST-ES-041-12 测试服务启动失败必须清理

测试工具启动外部服务失败时，必须终止已经创建的子进程，并对 readiness
等待设置明确上限。

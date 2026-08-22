# AIP 企业集成不变量

这些规则只约束 A2EO 当前实现的 AIP 子集，不构成 AIP 官方一致性认证。

## INV-AIP-001 Direct RPC 方法

Direct RPC request 的 method MUST 为 `rpc`，命令通过 `params.command`
传递。

## INV-AIP-002 Task 类型

TaskCommand、TaskResult 的类型标识、命令值和状态值必须与当前实现所对应的
AIP direct RPC 子集一致。

## INV-AIP-003 Product Data Items

当前实现的 Product 必须包含 `dataItems`。

## INV-AIP-004 Session 保持本地

A2EO 不把完整 Session 对象作为 direct message payload 序列化。

Message 只携带 `sessionId`。

## INV-AIP-005 Wire 身份不是企业权限

AIP `senderId` 必须与上游已经认证的 AIC 一致，之后才能映射为 A2EO
delegation subject。

## INV-AIP-006 仍然执行 Delegation

AIP 身份验证成功后，MUST NOT 跳过 A2EO 对
tenant、action、resource、amount、currency、expiry 和 revocation
的检查。

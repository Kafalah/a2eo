# 安全不变量

这些规则属于 A2EO 的协议要求，不是某种 Python 实现方式的偏好。

## TENANT-001 租户身份绑定

调用方 MUST NOT 只通过修改业务 Header 或请求字段选择另一个租户。

凭据、Principal 与租户的关系必须在可信认证或授权层建立。

## IDEM-001 Effect 幂等

同一个幂等 key 与同一个规范请求再次出现时，MUST 复用已有操作。

同一个 key 对应不同请求时，MUST 返回冲突，不得继续执行。

## STATE-001 状态只能合法推进

终态 MUST NOT 被迟到 Worker 结果覆盖。

状态更新必须使用 compare-and-set 或等价的原子状态保护。

## TRUST-001 策略来自可信来源

供应商资格、金额阈值、授权和其他治理事实 MUST NOT
直接接受被评估方或请求发起方的自声明。

## MSG-001 响应绑定

远程响应在被信任前，必须与预期的 trace、correlation、idempotency
key、sender、receiver 和 message type 匹配。

## REPLAY-001 消息重放拒绝

已经被某个任务接受的远程 message id MUST NOT 再次作为新的响应接受。

## SEM-001 业务数据一致性

part、supplier、route、destination、currency、quantity、time 和 cost
等跨对象数据必须保持一致。

非有限数值或明显不可能的数值 MUST 被拒绝。

## FAIL-001 无法验证时拒绝执行

关键策略或安全依赖缺失、不可用或无法验证时，MUST NOT
自动降级为允许执行。

## AUDIT-001 证据完整性

安全相关状态变化必须形成有序证据。

实现 SHOULD
提供可检测篡改的链式保护。该机制不替代外部不可变存储或数字签名。

## APPROVAL-001 审批上下文有效

人工审批 MUST NOT 授权已经过期的报价或无法验证的计划快照。

真实写操作执行前，系统必须重新验证审批所依据的关键业务条件。

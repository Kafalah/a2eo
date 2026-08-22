# 可靠性不变量

## REL-001 Lease 所有权

Worker 执行任务前 MUST 持有有效 task lease。

## REL-002 Fencing

每次重新取得 lease 时，fencing token 必须单调递增。

旧 token MUST NOT 提交新的任务状态。

## REL-003 外部调用前后检查所有权

Worker 在外部调用前和调用返回后都必须检查 lease 所有权。

## REL-004 Heartbeat

Heartbeat 只能延长当前 Worker 使用同一 token 持有且仍然有效的 lease。

## REL-005 自动重试有上限

Worker 连续故障时，自动重试必须有明确上限，不能无限执行。

## REL-006 外部写操作先建立 Effect

任何会产生外部业务影响的操作，在调用外部系统前 MUST 建立稳定 effect key
和 Effect reservation。

## REL-007 Effect 请求不可漂移

同一个 effect key 对应不同请求时 MUST 拒绝执行。

## REL-008 不确定结果必须明确保留

没有确认结果的 `RESERVED` 表示外部结果不确定，不能被解释为"没有执行"。

## REL-009 安全重放

下游没有证明能够对同一稳定 key 去重时，不确定 Effect MUST NOT 自动重放。

## REL-010 已完成 Effect 不再次调用

同一个已完成 Effect 收到相同 key 和请求时，MUST
返回已有结果，不得再次调用下游。

## REL-011 补偿是明确业务操作

补偿必须由明确业务动作实现，不能假设它能够把外部世界完全恢复到原状态。

## REL-012 补偿顺序

多步骤流程需要补偿时，SHOULD
按依赖关系的反向顺序执行，除非业务领域定义了更安全的顺序。

## REL-013 补偿处理器缺失

需要补偿但没有可用处理器，或处理器执行失败时，自动补偿必须停止并留下可审计记录。

## REL-014 内部执行状态不对外暴露

Worker id、fencing token 和 lease 时间 MUST NOT 通过面向租户的 Core、A2A
或 MCP 任务数据暴露。

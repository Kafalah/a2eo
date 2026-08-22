# A2EO 核心概念（中文）

## Effect

一次会改变真实企业系统状态的业务副作用，例如“创建采购单”“确认出库”“预约运输”。A2EO 给每一次业务意图一个稳定 `effect_key`，重试不能偷偷变成另一件事。

## RESERVED

A2EO 在调用企业系统之前先记录 Effect。调用过程中如果进程崩溃、网络断开、响应丢失，状态保留 `RESERVED`。它的含义是：**本地无法证明外部结果**。

## Reconciliation

不根据 HTTP 错误猜结果，而是用稳定业务键查询外部系统事实。`FOUND` 可以确认；普通 `NOT_FOUND` 只有在 Connector 明确具有足够强的保证时才能授权重试；否则进入人工异常闭环。

## Delegation

AIP/MCP/A2A 上游身份、能力或 Agent Card 不直接成为企业操作权限。A2EO 从可信存储解析 delegation reference，然后检查 tenant、subject、action、resource、amount、currency、expiry 等约束。

## Compensation

撤销也是企业副作用。取消采购单、取消运输等同样可能在提交后丢响应，因此 compensation 也必须拥有独立稳定 Effect 和恢复语义。

## Connector Contract

Connector 必须声明每一个 operation 的事实保证：是否支持稳定幂等键、是否可按 effect key 查询、`NOT_FOUND` 是否能证明没有发生、是否支持 compensation/dry-run。运行时不接受响应体临时“自称 retry_safe”来升级安全等级。

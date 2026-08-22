# Effect 生命周期

Effect 用于管理一次真实外部写操作从准备执行到最终确认的过程。

## 基本流程

``` text
Canonical Operation
        |
        v
授权通过
        |
        v
建立稳定 effect_key
        |
        v
RESERVED
        |
        v
调用 Connector
        |
        +-- 明确成功 ----------> COMPLETED
        |
        +-- 明确未发生 --------> FAILED
        |
        +-- 结果无法确认 ------> 保持 RESERVED
                                  |
                                  v
                                对账
```

## 为什么先建立 RESERVED

如果系统先调用 ERP，再记录本地状态，可能出现下面的情况：

1.  ERP 已经提交采购单。
2.  Worker 在本地记录结果前崩溃。
3.  新 Worker 看不到执行记录。
4.  系统再次创建采购单。

A2EO 要求先记录 Effect，再进入外部调用窗口。

这样即使调用过程中发生故障，恢复流程也知道这次业务操作已经开始。

## COMPLETED

只有当系统有足够证据确认外部写操作已经完成时，Effect 才进入
`COMPLETED`。

重复收到同一个 effect key
和同一个请求时，应返回已有结果，不再次调用外部系统。

## FAILED

`FAILED`
应表示系统能够确认目标写操作没有发生，或者操作在进入外部副作用之前被明确拒绝。

timeout、连接中断和响应丢失不能单独作为 `FAILED` 的依据。

## RESERVED 与不确定结果

如果请求可能已经到达外部系统，但本地没有得到可靠结果，Effect 保持
`RESERVED`。

系统随后根据 Connector 能力决定：

-   查询外部系统；
-   在有稳定服务端幂等保证时按同一 key 恢复；
-   或进入人工处置。

## 请求一致性

同一个 effect key 必须对应同一个业务意图。

如果
payload、操作、资源或授权上下文发生变化，应视为冲突，而不是继续复用原
Effect。

## UNRESOLVED

当人工流程决定停止自动处理，但仍无法证明外部操作是否发生时，Effect
可以进入 `UNRESOLVED`。

该状态保留真实的不确定性，不允许自动重放。

# A2A Binding

A2A Binding 将 A2A 任务和消息映射到 A2EO。

A2A 负责 Agent 之间的协作。A2EO 负责协作最终触发的企业写操作。

A2A task state 与 A2EO Effect state
分开处理。任务取消不能自动证明外部写操作已经撤销。

完整说明见 `docs/zh-CN/08-A2A集成.md`。

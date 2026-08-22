# 外部参考

A2EO 的 AIP、MCP 和 A2A Binding 需要参考对应协议的公开规范。

本文件只记录用于理解和实现 Binding
的外部来源。外部协议的具体版本应以各自官方发布内容为准。

## AIP 与 ACPs

A2EO 的 AIP Binding 参考 AIP/ACPs
社区公开的身份、交互和可信注册相关规范。

当前源码中的 direct RPC 映射使用 `ACPs-spec-AIP-v02.01` 所定义的
Message、TaskCommand、TaskResult、Product、DataItem 和 JSON-RPC `rpc`
结构。

身份边界参考 AIC 和可信注册相关定义。

A2EO 只实现源码中明确覆盖的子集，不把该 Binding 描述为完整 AIP
一致性实现。

## MCP

MCP Binding 参考 Model Context Protocol 的工具调用和协议对象。

A2EO 不重新定义 MCP，也不把 MCP 工具能力直接解释为企业权限。

## A2A

A2A Binding 参考 Agent2Agent Protocol 的任务和消息模型。

A2EO 只负责把需要改变企业状态的部分映射到自己的执行流程。

## 使用原则

外部协议负责各自的消息、身份、工具或任务语义。

A2EO
只消费经过可信边界确认的信息，并继续执行企业侧的委托、授权、Effect、Connector
和恢复规则。

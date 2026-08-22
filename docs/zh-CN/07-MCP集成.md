# MCP 集成

MCP Binding 用于把 MCP 工具调用接入 A2EO 的企业执行流程。

MCP 负责工具协议本身。A2EO 不重新定义 MCP。

## 适用场景

当 MCP Tool 只读取数据时，可以按应用需要直接处理。

当 Tool 会创建、修改或取消真实企业对象时，应进入 A2EO 的授权、Effect 和
Connector 流程。

例如：

``` text
MCP Tool Call
      |
      v
A2EO Operation
      |
      v
Delegation / Authorization
      |
      v
Effect
      |
      v
Connector
      |
      v
ERP
```

## 权限边界

Tool 名称、参数或客户端能力不能直接成为企业权限。

即使 MCP 调用本身有效，A2EO 仍需要验证租户、主体、委托和具体企业操作。

## 超时处理

如果 `create_purchase_order` 调用后出现 timeout，A2EO
不能直接判断采购单未创建。

Effect 应保留真实的不确定状态，并根据 Connector 能力进行对账或人工处置。

## 状态映射

MCP Binding 可以把 A2EO 任务结果转换成 MCP 可消费的返回值，但不能改变
Effect 的事实状态。

Worker lease、fencing token 等内部运行时信息不应暴露到面向租户的 MCP
数据中。

# AIP 集成

AIP Binding 用于把经过可信边界确认的 AIP 身份和交互对象映射到 A2EO。

A2EO 不签发 AIC 或 CAI，也不替代 AIP Registry、Discovery
或认证基础设施。

## 身份进入 A2EO

A2EO 接收上游已经认证的 AIC。

AIP 消息中的 `senderId` 必须与这个已认证 AIC 一致。

如果两者不一致，应在企业委托检查之前拒绝请求。

通过身份验证后，AIC 可以映射为 A2EO
Principal，但仍然没有自动获得企业写操作权限。

## ACS 与企业权限

ACS 中的 skills 或 capability 用于描述 Agent 能力。

这些信息不能直接成为创建采购单、修改库存等企业权限。

企业权限必须由 A2EO 侧可信的委托或策略决定。

## Canonical Operation

AIP 请求进入企业执行流程时，需要形成 Canonical Operation。

它包含：

``` text
task
tenant
action
resource
amount
currency
connector payload
```

授权检查和真实 Connector 调用必须使用同一个 Canonical Operation。

## 委托

请求可以携带 `delegation_ref`。

A2EO 使用该引用从可信服务端状态解析 Delegation Grant，并检查
Agent、租户、操作、资源、金额、币种、有效期和撤销状态。

Agent 自己构造的 Grant 不能作为权限来源。

## Effect 绑定

通过授权后，经过清洗的身份和授权信息可以写入 Effect execution context。

同一个 effect key 不能在不同请求或不同授权上下文之间复用。

## Direct RPC 子集

当前源码实现 AIP direct RPC 所需的一组对象，包括
Message、TaskCommand、TaskResult、TaskStatus、Product、DataItem 和
JSON-RPC `rpc`。

该实现只声明源码和测试覆盖的范围，不代表完整 AIP 协议实现。

## CAI 引用

源码中的 `a2eo-cai://...` 是 A2EO 自己的实验性引用格式。

它不是 AIP 或 ACPs 标准定义的 CAI URI scheme。

实现和文档中应保持这个边界。

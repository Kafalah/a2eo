# A2EO 架构

A2EO 的结构围绕一个问题展开：当 Agent
需要改变真实企业系统状态时，系统如何确定权限、记录操作、处理不确定结果并恢复。

## 分层

``` text
Agent 或应用
    |
    v
AIP / MCP / A2A Binding
    |
    v
A2EO Core
    |
    +-- 身份与委托
    +-- Canonical Operation
    +-- Effect
    +-- 对账与补偿
    +-- 人工处置
    |
    v
Connector
    |
    v
ERP / MES / WMS / TMS
```

Binding 处理协议映射。

Core 处理企业执行规则。

Connector 处理具体外部系统 API。

## 执行过程

一次外部写操作通常经过以下过程：

1.  接收结构化请求。
2.  验证数据格式和业务语义。
3.  从可信上下文确定调用主体和租户。
4.  解析委托并检查企业权限。
5.  生成 Canonical Operation。
6.  为本次外部写操作建立稳定 Effect。
7.  调用 Connector。
8.  根据外部结果确认 Effect，或进入对账。
9.  必要时执行补偿或人工处置。
10. 保存执行证据。

## Canonical Operation

Canonical Operation 将授权对象和实际执行对象放在同一个结构中。

它包含任务、租户、操作、资源、金额、币种和 Connector
payload。这样可以避免系统批准了一组参数，却向企业系统发送另一组参数。

## Effect

Effect 是一次外部业务影响的持久化记录。

A2EO 在外部调用之前建立
Effect。这样即使进程在调用期间崩溃，恢复流程仍然知道某次写操作已经进入执行窗口。

`RESERVED` 表示结果尚未确认。它不能被理解为"外部没有执行"。

## Connector

Connector 将 Canonical Operation 映射到具体企业系统。

每个 Connector operation
都需要独立声明恢复能力。例如创建采购单可能支持稳定幂等，而取消采购单未必支持。A2EO
不允许把一个 operation 的保证自动套用到另一个 operation。

## 对账

当外部结果未知时，A2EO 优先通过 Connector 查询外部事实。

查询得到 `FOUND` 时，可以根据证据确认操作。

`NOT_FOUND` 只有在 Connector Contract
明确说明该结果能够证明操作未发生时，才具有强结论。

查询本身不可靠或出现多个匹配对象时，应保持不确定并进入人工处置。

## 补偿

补偿用于撤销或修正已经完成的业务操作。

补偿本身也是外部写操作，因此需要独立
Effect。前向操作的幂等能力不能自动继承给补偿操作。

## 并发执行

参考实现使用 lease 和 fencing token 防止失去任务所有权的 Worker
写入迟到结果。

这属于运行时实现机制。其他实现可以使用不同技术，只要能够保证过期执行者不能覆盖当前状态。

## 一致性验证

`conformance/` 定义协议不变量和 Connector Failure Matrix。

`tests/` 验证参考实现是否保持这些规则。

一致性测试关注正常执行，也关注超时、响应丢失、重复对象、权限冲突和补偿失败等故障窗口。

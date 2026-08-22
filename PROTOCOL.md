# A2EO 协议定义

## 1. 目的

A2EO 定义 AI Agent 对真实企业系统执行写操作时需要遵守的基本规则。

这里的企业系统包括 ERP、MES、WMS、TMS 以及其他保存真实业务状态的系统。

A2EO 主要处理四类问题：

1.  谁可以执行这次企业操作。
2.  如何识别同一次外部写操作，避免重复执行。
3.  网络或进程故障后，如何确认外部系统的真实结果。
4.  无法自动确认时，如何对账、补偿或交给人工处理。

A2EO 不定义 Agent 如何推理，也不替代 AIP、MCP、A2A 或企业系统自身 API。

## 2. 规范用词

本文档使用以下词表示要求强度：

-   MUST：实现必须满足。
-   MUST NOT：实现禁止执行。
-   SHOULD：通常应满足，偏离时应有明确理由。
-   MAY：实现可以选择支持。

## 3. 基本结构

A2EO 的执行关系如下：

``` text
Agent 或应用
    |
    v
Binding 或原生接口
    |
    v
身份与委托
    |
    v
Canonical Operation
    |
    v
Effect
    |
    v
Connector
    |
    v
企业系统
```

Binding 负责把外部协议对象映射到 A2EO。

Core 负责企业操作的授权、Effect 和恢复规则。

Connector 负责调用具体企业系统。

Binding 和 Connector MUST NOT 绕过 Core 的授权和 Effect 规则。

## 4. 租户与可信身份

每次企业操作都必须属于明确的租户或等价信任域。

调用方 MUST NOT 只通过修改请求中的 `tenant_id` 或 Header
切换到另一个租户。

可信身份与租户的关系必须由认证或授权层建立。

同一次操作中的 Task、Canonical Operation、Delegation Grant
和人工处置权限必须保持租户一致。

发现租户冲突时，系统 MUST 拒绝执行，并且 MUST NOT 调用外部写接口。

## 5. Canonical Operation

Canonical Operation 表示一次已经标准化的企业操作。

当前参考模型包含：

``` text
task_id
tenant_id
action
resource_id
amount
currency
payload
```

`task_id` 表示所属任务。

`tenant_id` 表示企业租户。

`action` 表示操作类型。

`resource_id` 表示操作作用的业务资源。

`amount` 和 `currency` 用于需要金额约束的操作。

`payload` 是最终发送给 Connector 的业务数据。

授权检查和真实 Connector 调用 MUST 使用同一个 Canonical Operation。

系统 MUST NOT 在授权完成后替换真实
payload，使批准内容与实际执行内容不同。

### 5.1 数据要求

`task_id`、`tenant_id`、`action` 和 `resource_id` 必须是非空字符串。

金额必须是有限数值，并且不能为负数。

存在金额时必须同时存在货币代码。

货币代码使用三位大写字母形式，例如 `CNY`、`USD`。

payload 必须能够表示为严格 JSON
数据。非有限浮点数、非字符串对象键或不能序列化为 JSON 的对象必须被拒绝。

如果 payload 顶层同时包含 `amount` 或
`currency`，其值必须与授权使用的金额和币种一致。

### 5.2 操作摘要

实现 SHOULD 为 Canonical Operation 生成确定性摘要。

参考实现对稳定 JSON 表示计算 SHA-256。

该摘要用于把授权证据、Effect 和实际执行内容绑定到同一次操作。

## 6. Delegation

Delegation 表示一个可信主体把有限企业操作权限委托给指定 Agent
或其他主体。

当前 Grant 至少包含：

``` text
grant_id
tenant_id
issuer_principal
delegate_agent_id
status
allowed_actions
resource_prefixes
expires_at
```

实现还可以使用金额和币种限制。

### 6.1 可信来源

请求可以携带 `delegation_ref`。

运行时必须使用这个引用从可信服务端存储或可信授权系统读取 Grant。

请求中自行携带的完整 Grant、权限范围、金额上限或过期时间 MUST NOT
直接作为权限来源。

### 6.2 授权检查

执行外部写操作前，运行时至少检查：

1.  Grant 存在并处于有效状态。
2.  Grant 未过期，也未撤销。
3.  Grant 与当前租户一致。
4.  被委托主体与当前主体一致。
5.  当前 action 在允许范围内。
6.  当前 resource 在允许范围内。
7.  金额和币种满足限制。

任一关键条件不满足时，系统 MUST 拒绝执行。

被拒绝的操作 MUST NOT 调用外部 Connector。

### 6.3 授权证据

授权结果 SHOULD 记录 delegation reference、decision code、action 和
Canonical Operation hash。

证据 MUST NOT 保存访问令牌、私钥、客户端密钥或其他等价凭据。

## 7. Effect

Effect 是一次外部业务影响的持久化记录。

创建采购单、修改库存、提交运输任务和取消已完成业务操作都属于可能需要
Effect 的外部写操作。

任何可能改变外部企业状态的操作，在调用外部系统前 MUST 先建立稳定
Effect。

### 7.1 Effect Key

每个 Effect 必须具有稳定 `effect_key`。

这个 key 用于识别同一次业务操作，并支持重复请求检测、对账和恢复。

同一个 effect key 再次出现时：

-   请求与已记录内容一致，可以进入规定的重放或返回已有结果流程。
-   请求内容不同，MUST 拒绝。
-   与原记录相比，授权执行上下文发生冲突，MUST 拒绝。

系统 MUST NOT 通过生成新的 effect key 绕过已经存在的不确定操作。

### 7.2 Effect 状态

当前主要状态为：

``` text
RESERVED
COMPLETED
FAILED
COMPENSATED
UNRESOLVED
```

`RESERVED` 表示本地已经记录执行意图，但还不能确认外部结果。

`COMPLETED` 表示外部操作已经得到确认。

`FAILED` 表示操作明确失败，并且目标副作用可以被确认没有发生。

`COMPENSATED` 表示原操作对应的补偿已经得到确认。

`UNRESOLVED`
表示系统和人工流程都没有得到足够证据确定外部事实，但自动处理已经停止。

### 7.3 基本执行过程

``` text
effect_key
    |
    v
RESERVED
    |
    v
调用 Connector
    |
    +-- 确认成功 ----------> COMPLETED
    |
    +-- 确认未发生 --------> FAILED
    |
    +-- 结果不确定 --------> RESERVED
```

外部结果只有在有足够证据时才能进入确定状态。

## 8. 不确定结果

以下情况不能单独证明外部写操作没有发生：

-   timeout；
-   网络连接中断；
-   请求发送后的 5xx；
-   响应丢失；
-   Worker 在调用后崩溃；
-   响应无法解析；
-   调用方停止等待。

发生这些情况时，系统 MUST 保留结果不确定这一事实。

系统 MUST NOT 为了结束流程而直接把未知结果改为普通失败。

## 9. 幂等与重放

已经 `COMPLETED` 的 Effect 收到相同 key 和相同请求时，MUST
返回已有结果，不得再次调用外部系统。

已有 `RESERVED` Effect 只有在外部系统确实提供同一稳定 key
的服务端幂等保证时，才可以按照 Connector Contract 进行安全重放。

如果没有这种保证，系统 MUST NOT 盲目再次执行写操作。

重放安全不能根据 Agent 判断、模型判断、一次成功调用、厂商名称或
Connector 响应中的临时字段推断。

它必须来自可信 Connector Contract，并由真实外部系统行为支持。

## 10. Worker 所有权

并发 Worker 实现必须防止已经失去任务所有权的 Worker 写入迟到结果。

参考实现使用 lease 和 fencing token。

Worker 在外部调用前应确认自己仍然拥有任务。

外部调用返回后，在写入最终 Effect 状态之前必须再次确认所有权。

如果 Worker 在调用期间失去 lease，它 MUST NOT 提交最终结果。

新的 Worker 应根据已经持久化的 Effect 恢复，而不是假设旧 Worker
没有执行外部操作。

其他实现可以使用不同并发机制，只要满足相同结果。

## 11. Connector

Connector 将 A2EO 已经授权的企业操作转换成具体外部系统调用。

Connector 不负责授予企业权限。

### 11.1 Descriptor

执行写操作的 Connector 必须声明 Descriptor。

Descriptor 至少包含：

``` text
connector_id
system_type
operations
operation_contracts
contract_version
```

每个 operation 都需要独立的能力声明。

一个 operation 的恢复能力 MUST NOT 自动应用到另一个 operation。

### 11.2 写操作结果

Connector 写操作结果使用：

``` text
COMPLETED
REJECTED
UNKNOWN
```

`COMPLETED` 表示已经确认外部操作完成。

`REJECTED` 表示已经确认操作被拒绝，并且目标副作用没有发生。

`UNKNOWN` 表示无法确定外部结果。

`UNKNOWN` MUST NOT 被转换成普通失败后自动重试。

### 11.3 查询结果

对账查询使用：

``` text
FOUND
NOT_FOUND
UNKNOWN
```

`FOUND` 表示找到对应外部对象。

`NOT_FOUND` 表示当前查询没有找到对象。

`UNKNOWN` 表示查询无法形成可靠结论。

`NOT_FOUND` 是否能够证明原写操作没有发生，必须由 operation contract
明确说明。

## 12. Connector 能力

每个写 operation 根据实际外部系统行为声明能力。

当前能力包括：

``` text
supports_stable_idempotency_key
supports_lookup_by_effect_key
supports_compensation
supports_dry_run
not_found_proves_no_effect

compensation_supports_stable_idempotency_key
compensation_supports_lookup_by_effect_key
compensation_not_found_proves_no_effect

supports_async_confirmation
supports_cancellation
external_reference_stable
```

### 12.1 稳定幂等

`supports_stable_idempotency_key=true`
只有在外部系统存在真实服务端保证时才能声明。

有效依据可以是原生 idempotency key、数据库唯一约束或等价的原子唯一机制。

客户端缓存或进程内记录不能作为服务端幂等保证。

### 12.2 查询

`supports_lookup_by_effect_key=true` 表示 Connector 可以根据稳定 Effect
身份查询外部结果。

该能力不自动表示 `NOT_FOUND` 是强结论。

### 12.3 NOT_FOUND

只有 `not_found_proves_no_effect=true` 时，`NOT_FOUND`
才能作为"外部操作没有发生"的可靠证据。

最终一致查询、索引延迟或查询范围不完整的系统通常不应声明该能力。

### 12.4 补偿

补偿能力必须独立声明。

前向写操作支持稳定幂等，不代表补偿也支持。

前向查询的可靠性也不能自动应用到补偿查询。

### 12.5 Dry Run

`supports_dry_run=true` 表示 Connector
提供不会改变真实业务状态的预检查能力。

如果没有该能力，Shadow Mode 只能保留 proposal，不得回退为真实写操作。

## 13. 对账

当 Effect 为 `RESERVED` 且外部结果无法确认时，系统可以进入对账。

``` text
RESERVED
    |
    v
lookup
    |
    +-- FOUND ------> 根据证据确认
    |
    +-- NOT_FOUND --> 根据 Contract 判断证据强度
    |
    +-- UNKNOWN ----> 继续调查或人工处置
```

如果查询得到多个匹配对象，Connector MUST 返回不确定结果。

系统 MUST NOT 任意选择其中一个对象继续。

如果 Connector
不支持查询，也没有稳定幂等保证，结果不确定的写操作应进入人工处置。

## 14. 补偿

补偿用于撤销或修正已经完成的企业操作。

补偿不是数据库 rollback，也不能假设业务世界一定恢复到原始状态。

真实补偿 MUST 作为独立 Effect。

``` text
原 Effect: COMPLETED
        |
        v
补偿 Effect: RESERVED
        |
        v
调用外部补偿操作
        |
        +-- 确认成功 --> 补偿 Effect COMPLETED
        |                原 Effect COMPENSATED
        |
        +-- 结果未知 --> 补偿 Effect 保持 RESERVED
```

原 Effect 只有在补偿 Effect 得到确认后才能进入 `COMPENSATED`。

同一个原 Effect 应使用唯一、稳定的补偿 Effect key。

补偿结果不确定时，MUST NOT 通过更换 key 再次执行相同补偿。

## 15. 人工处置

系统没有足够证据安全自动处理时，应建立持久化人工处置记录。

常见情况包括：

-   写操作结果未知且无法可靠查询；
-   查询得到弱 `NOT_FOUND`；
-   同一 effect key 对应多个外部对象；
-   补偿结果未知；
-   Connector 无法提供足够恢复保证。

人工决议必须来自可信操作人员，并检查租户、权限、认证上下文和证据。

同一个歧义 Effect 已经存在开放的人工处置时，系统 SHOULD
复用该记录，而不是重复创建多个独立事项。

如果最终仍不能确定外部事实，Effect 应进入 `UNRESOLVED`。

`UNRESOLVED` Effect MUST NOT 自动重放。

## 16. Shadow Mode

Shadow Mode 用于在不执行真实写操作的情况下检查 Agent 提议。

Shadow Mode MUST NOT 调用 Connector 的真实写接口。

如果 Connector 支持 dry run，可以执行非写入的预检查。

如果不支持 dry run，只能记录 proposal 和相关证据。

## 17. Task

参考运行时使用以下任务状态：

``` text
SUBMITTED
WORKING
INPUT_REQUIRED
COMPLETED
FAILED
CANCELED
REJECTED
```

Task 状态与 Effect 状态是不同概念。

Task 失败不能用于推断某个外部 Effect 没有发生。

终态不得被迟到 Worker 结果覆盖。

## 18. 人工审批

企业策略要求人工审批时，真实写操作必须在审批完成后执行。

审批应绑定经过验证的业务计划或 Canonical
Operation，而不是只绑定一段可变自然语言。

执行真实写操作前，系统 SHOULD
重新检查审批所依据的关键条件是否仍然有效，例如报价有效期、计划版本和关键业务字段。

已经过期或无法验证的审批上下文不能继续授权真实写操作。

## 19. 消息与响应绑定

A2EO 与远程 Agent 或服务交换消息时，响应必须与原请求匹配。

实现应检查 trace、correlation、message id、idempotency
key、sender、receiver 和预期消息类型。

已经被任务接受过的远程 message id MUST NOT 再次作为新响应接受。

跨对象业务数据也应保持一致，例如供应商、路线、目的地、币种、数量、时间和成本。

## 20. 审计与证据

安全相关状态变化应形成有序证据。

证据应能够回答：

-   谁发起操作；
-   使用了哪个委托；
-   授权结果是什么；
-   实际执行了哪个 Canonical Operation；
-   使用了哪个 Effect key；
-   调用了哪个 Connector operation；
-   外部结果如何确认；
-   是否发生对账；
-   是否执行补偿；
-   是否进入人工处置。

参考实现使用 hash chain 检测审计记录被修改。

Hash chain
不等于外部不可变日志或数字签名。生产环境可以使用更强的审计基础设施。

## 21. A2EO Envelope

A2EO 提供通用消息 Envelope Schema。

当前主要字段包括：

``` text
spec_version
message_id
trace_id
kind
type
sender
receiver
created_at
payload
```

Envelope 是 A2EO 自己的数据结构。

AIP、MCP 和 A2A Binding 可以继续使用各自的 wire format，只在边界处映射
A2EO 所需信息。

## 22. 领域 Schema

源码包含采购和物流参考领域 Schema，例如 Material
Requirement、RFQ、Quote、Procurement Plan、Purchase Order、Transport
Option 和 Goods Receipt。

这些 Schema 用于参考实现和测试。

A2EO Core 不限定在采购物流领域。其他领域可以定义自己的业务
Schema，但仍需遵守身份、授权、Effect、Connector 和恢复规则。

## 23. AIP Binding

AIP Binding 接收上游已经验证的 AIC，并检查 AIP wire `senderId`
与该身份一致。

通过验证的 AIC 可以映射为 A2EO Principal，但仍需经过企业委托和授权。

ACS skills 或 capability 不能直接成为企业权限。

源码中的 `a2eo-cai://` 是 A2EO 自己的实验性引用格式，不是 AIP/ACPs 标准
URI。

当前实现覆盖 direct RPC 所需的一组对象和 JSON-RPC `rpc`
映射，只声明源码与测试覆盖的子集。

## 24. MCP Binding

MCP Binding 将 MCP 工具调用映射到 A2EO。

MCP 工具能力不等于企业权限。

会改变真实企业状态的 Tool 调用仍然需要经过 A2EO 的委托、授权、Effect 和
Connector 流程。

Binding 可以映射任务和结果，但不能改变 Effect 的真实状态。

## 25. A2A Binding

A2A Binding 将 A2A 任务和消息映射到 A2EO。

A2A 任务取消不代表已经发送到企业系统的写操作被撤销。

如果外部操作已经发生，需要使用 Connector 的补偿流程。

## 26. ERPNext 与 Odoo 参考 Connector

源码包含 ERPNext 和 Odoo Connector，用于展示 Connector Contract
如何映射到真实企业系统。

参考 Connector 不代表对应厂商的官方认证。

实际部署必须根据目标系统配置和真实 API 行为重新验证 operation
capabilities。

ERPNext 参考实现不会隐藏写操作 HTTP retry。

查询到多个相同 Effect 对象时返回不确定结果。

只有部署方能够证明真实服务端唯一约束时，才应声明稳定幂等能力。

## 27. Connector Failure Matrix

A2EO 使用 Failure Matrix 验证 Connector 在现实故障窗口中的行为。

当前机器可读矩阵包含 `CF-001` 到 `CF-020`。

测试覆盖正常成功、commit 前后
timeout、响应丢失、查询结果强弱、重复外部对象、重复调用、权限冲突、5xx、网络中断、补偿失败和人工处置。

无法在指定环境中构造的测试必须明确标记为 skip。

未执行的测试不能记录为 pass。

## 28. 一致性

实现不能因为"可以调用 Connector"就声明符合 A2EO。

一致性验证应覆盖实现实际使用的协议范围，包括：

-   Security；
-   Reliability；
-   Delegation；
-   Connector；
-   Compensation 和 Manual Resolution；
-   使用 AIP Binding 时的 AIP Trust Context；
-   对应的 Connector Failure Matrix。

第三方实现可以使用不同语言和测试框架，但必须保持等价行为。

## 29. 核心原则

符合 A2EO 的实现应保持以下原则：

1.  身份与租户必须来自可信边界。
2.  身份或能力描述不等于企业权限。
3.  授权对象必须与真实执行对象一致。
4.  外部写操作必须先建立 Effect，再调用外部系统。
5.  timeout 不等于操作没有发生。
6.  未知结果必须被明确保留。
7.  自动重试必须有真实幂等或恢复依据。
8.  弱 `NOT_FOUND` 不能证明操作没有发生。
9.  补偿是新的外部写操作。
10. 人工处置需要可信身份、权限和证据。
11. Binding 不能绕过 Core。
12. Connector 不能自行提高恢复保证。
13. 一致性测试必须覆盖故障路径，而不只覆盖正常成功。

## 30. 实现边界

A2EO 仓库同时包含协议和 Python 参考实现。

协议要求主要由：

``` text
PROTOCOL.md
schemas/
conformance/
```

表达。

参考实现主要位于：

``` text
src/a2eo/
governance/
reliability/
connectors/
hosted/
```

Binding 位于：

``` text
bindings/aip/
bindings/mcp/
bindings/a2a/
```

Python、SQLite、Pydantic、FastAPI 等具体技术不是协议强制要求。

其他语言和架构只要保持相同协议行为，就可以实现 A2EO。

## 31. 第三方实现的基本要求

需要执行真实企业写操作的实现通常至少需要：

1.  可信身份和租户解析。
2.  结构化输入验证。
3.  Canonical Operation。
4.  企业委托或等价授权。
5.  持久化 Effect。
6.  请求冲突检测。
7.  Connector Descriptor 和 operation capabilities。
8.  外部写操作执行。
9.  对账。
10. 补偿。
11. 人工处置。
12. 审计证据。
13. 一致性测试。

只实现部分能力时，应明确声明实现范围，不应把未实现部分描述为已经符合协议。

## 32. 第三方 Connector 的基本要求

第三方 Connector 应：

1.  定义唯一 `connector_id`。
2.  定义 `system_type`。
3.  列出支持的 operations。
4.  为每个 operation 声明独立 capabilities。
5.  明确稳定幂等是否由真实服务端保证。
6.  明确是否支持按 Effect 查询。
7.  明确 `NOT_FOUND` 是否能够证明 no-effect。
8.  明确是否支持补偿。
9.  单独声明补偿的恢复能力。
10. 避免隐藏写操作重试。
11. 把 timeout 和响应丢失作为不确定结果处理。
12. 多个匹配对象返回不确定结果。
13. 运行适用的 Failure Matrix。
14. 对无法执行的测试明确标记 skip。

## 33. 第三方 Binding 的基本要求

新的 Binding 应：

1.  保持外部协议自己的 wire semantics。
2.  把可信身份映射到 A2EO。
3.  不把消息中的能力声明直接当成企业权限。
4.  保持租户边界。
5.  把企业写操作转换成 Canonical Operation。
6.  使用 A2EO 的委托和授权规则。
7.  使用相同 Effect 和 Connector 执行规则。
8.  不泄露 Worker 内部 lease 或 fencing 状态。
9.  正确映射任务和结果，但不改变 Effect 事实。
10. 为 Binding 特有的身份和状态映射增加测试。

## 34. 非目标

A2EO 不定义：

-   通用 Agent runtime；
-   LLM 编排框架；
-   Agent discovery 标准；
-   AIP、MCP 或 A2A 的替代协议；
-   ERP 通用业务数据模型；
-   分布式事务协议；
-   exactly-once 网络传输；
-   生产级身份基础设施；
-   法规或行业认证。

A2EO 的范围是企业写操作的授权、执行、恢复和证据。

# A2EO Glossary / 中英术语表

| English | 中文理解 | 在本项目里的含义 |
|---|---|---|
| Agent | 智能体 | 可以代表某个主体处理任务的软件执行单元 |
| Profile | 垂直扩展规范 | 在通用协议之上定义物流/工业业务语义和规则 |
| Protocol | 协议 | 约定系统之间如何通信和理解消息 |
| Binding | 绑定/适配 | 把 A2EO 核心业务语义映射到 AIP、A2A 或 MCP |
| Schema | 数据结构规范 | 规定字段名称、类型、必填项和合法范围 |
| Envelope | 消息信封/消息外壳 | 包裹业务 payload 的统一元数据结构 |
| Payload | 业务载荷 | 消息中真正的 RFQ、Quote 等业务数据 |
| RFQ | Request for Quotation，询价请求 | 买方向供应商询问价格、库存、交期等 |
| Quote | 报价 | 供应商针对 RFQ 返回的价格与履约条件 |
| Policy | 策略/规则 | 决定 Agent 是否允许自动执行的确定性规则 |
| Policy Engine | 策略引擎 | 执行规则判断的软件模块，不应依赖 LLM 自由判断 |
| Idempotency | 幂等 | 同一执行请求重复发送也只产生一次业务效果 |
| Idempotency Key | 幂等键 | 用于识别“这是同一个业务请求”的唯一键 |
| Trace ID | 链路追踪 ID | 把同一次业务链中的多条消息串起来 |
| Correlation ID | 关联 ID | 将消息关联到 RFQ、PR、PO 等具体业务对象 |
| Capability | 能力 | 某个 Agent 声明自己能做的动作，如 `quote.submit` |
| Authorization | 授权 | 判断某个 Agent 是否有权执行某个能力 |
| Human Approval | 人工审批 | 风险或金额较高时暂停自动执行，交由人确认 |
| Deterministic | 确定性 | 相同条件按照明确规则得到可解释结果 |
| Reference Implementation | 参考实现 | 用于说明和验证规范的示例代码，不等于生产产品 |
| Conformance Test | 一致性测试 | 验证实现是否符合规范预期行为的测试 |
| Runtime | 运行时 | 在生产环境执行协议、策略、审计和连接器的系统 |
| Gateway | 网关 | Agent 与 ERP/WMS/TMS 等企业系统之间的控制入口 |

# Project Overview / 项目总览

## 中文

A2EO — Agent-to-Enterprise Operations，是面向 Agent 与真实企业业务操作之间的可信执行与互操作层。它不创建另一个通用 Agent 协议，也不替代 AIP、A2A 或 MCP；这些协议/交互面可以作为 Binding，被映射进 A2EO 的企业操作语义。

A2EO 当前优先解决五类问题：

1. **业务语义**：把“下单、运输、收货、取消”等从自然语言转成结构化 enterprise operation；
2. **授权边界**：identity、delegation、authorization、policy、approval 分层，不接受 Agent 自报权限；
3. **外部副作用**：以 stable Effect Key 管理 `RESERVE -> INVOKE -> CONFIRM`；
4. **异常恢复**：超时/响应丢失/崩溃后依赖 operation-level Connector Contract 对账，不 blind retry；
5. **证据与责任**：自动恢复证据不足时 fail closed，进入持久化人工异常处置。

当前第一个 Domain Profile 是 Industrial & Logistics，参考场景为工业紧急备件采购与物流协同。物流不是项目永久范围上限；后续范围必须由企业 PoC 的真实语义差异推动。

### 不可改变的两条原则

- **Agent capability ≠ authorization**。
- **`RESERVED` = external outcome unknown**，不是“什么都没发生”。

### 推荐阅读

第一次接触：`docs/introduction.zh-CN.md` → `01-quickstart-zh-en.md` → `docs/architecture.md`。

## English

A2EO — Agent-to-Enterprise Operations — is a trusted execution and interoperability layer between Agents and real enterprise operations. It does not define a replacement for AIP, A2A or MCP. Those protocols can remain peer Binding surfaces while A2EO handles enterprise-operation semantics, authority, side effects, recovery and evidence.

The current engineering focus is: structured business semantics, trusted delegation/authorization, stable external Effect identity, operation-level Connector contracts, reconciliation, Compensation-as-an-Effect, durable exceptional human resolution and auditable evidence.

Industrial & Logistics is the first domain profile and validation scenario, not the permanent scope ceiling.

Start with `docs/introduction.en.md`, then the Quickstart and Architecture documents.

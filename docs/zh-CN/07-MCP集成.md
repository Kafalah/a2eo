# 07｜MCP 集成

v0.4.5 对 MCP 的策略是**兼容维护，不扩张职责**。

MCP 适合让 Agent/LLM 应用发现和调用工具。A2EO 关注工具调用一旦会真正改变企业系统状态之后的执行语义。

```text
MCP Tool Call
      ↓
A2EO Operation
      ↓
Authorization + Effect
      ↓
Connector
      ↓
ERP/MES/WMS/TMS
```

如果 MCP Tool `create_purchase_order` 返回 timeout，A2EO 不能简单把 timeout 当成“未创建”。这就是 Binding 与 Execution Core 的职责边界。

本版要求：旧 MCP Adapter 行为和测试不退化；中文用户能理解边界。A2EO 不实现一套自己的 MCP Authorization Server。

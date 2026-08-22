# MCP Binding — v0.4.5-alpha

MCP 在 A2EO 中是**兼容 Binding**。MCP 负责让 Agent/LLM 应用访问 Tool/Resource；A2EO 负责当这些调用会真正改变企业状态时，进行授权、Effect、恢复与证据管理。

```text
MCP Tool Call → A2EO Operation → Effect → Connector → ERP/MES/WMS/TMS
```

v0.4.5 不扩展一套新的 MCP 安全/身份体系，只保证已有 Adapter 与测试不退化。

中文说明：[`../../docs/zh-CN/07-MCP集成.md`](../../docs/zh-CN/07-MCP集成.md)

# A2EO 中文文档中心

> v0.4.5-alpha 的目标：**只读中文，也能理解、安装、运行、开发 Connector、接入 AIP，并知道 A2EO 的安全边界。**

如果你第一次接触 A2EO，请严格按下面顺序阅读，不需要先看 `spec/` 或英文文档。

1. [00 项目总览](00-项目总览.md)：A2EO 是什么、为什么存在、与 AIP/MCP/A2A 的关系。
2. [01 快速开始](01-快速开始.md)：环境诊断、10 分钟本地跑通。
3. [02 核心概念](02-核心概念.md)：Operation、Effect、RESERVED、Reconciliation 等。
4. [03 Effect 生命周期](03-Effect生命周期.md)：一次真实企业副作用如何从意图走到确认。
5. [04 安全、身份与委托](04-安全身份与委托.md)：Capability ≠ Authority，谁代表谁做什么。
6. [05 Connector 开发](05-Connector开发.md)：如何安全接 ERP/MES/WMS/TMS。
7. [06 AIP 集成](06-AIP集成.md)：AIP Trust Context v2 与企业执行上下文。
8. [07 MCP 集成](07-MCP集成.md)：MCP 作为兼容 Binding 的边界。
9. [08 A2A 集成](08-A2A集成.md)：多 Agent 协作进入 A2EO 的边界。
10. [09 对账、补偿与人工处置](09-对账补偿与人工处置.md)。
11. [10 一致性与测试](10-一致性与测试.md)：如何验证没有破坏安全不变量。
12. [11 ERPNext 真实 Demo](11-ERPNext真实Demo.md)：response-loss-after-commit 演示。
13. [12 部署与 PoC](12-部署与PoC.md)：从本地实验走向企业 PoC。
14. [13 贡献指南](13-贡献指南.md)：怎样提交文档、测试、Connector 和企业现实案例。

## 建议第一次只记住三句话

- **能调用 API，不等于有权改变企业状态。**
- **超时不等于外部操作没有发生。**
- **AIP/MCP/A2A 负责连接与协作，A2EO 负责真实企业副作用的可靠执行与证据。**

历史中英混排文档仍保留用于兼容旧链接，但不再是中文用户主路径。

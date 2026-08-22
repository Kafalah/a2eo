# A2EO 中文手册

这组文档用于理解和实现
A2EO。内容从基本概念开始，逐步进入外部写操作、Connector 和协议集成。

## 建议阅读顺序

1.  [项目总览](00-项目总览.md)
2.  [快速开始](01-快速开始.md)
3.  [核心概念](02-核心概念.md)
4.  [Effect 生命周期](03-Effect生命周期.md)
5.  [安全、身份与委托](04-安全身份与委托.md)
6.  [Connector 开发](05-Connector开发.md)
7.  [AIP 集成](06-AIP集成.md)
8.  [MCP 集成](07-MCP集成.md)
9.  [A2A 集成](08-A2A集成.md)
10. [对账、补偿与人工处置](09-对账补偿与人工处置.md)
11. [一致性与测试](10-一致性与测试.md)
12. [Connector 一致性与 Failure
    Matrix](11-Connector一致性与FailureMatrix.md)

完整协议要求见项目根目录的 `PROTOCOL.md`。

如果只准备开发一个 Connector，可以先阅读核心概念、Effect
生命周期、Connector 开发和 Connector 一致性。

如果只准备接入 AIP、MCP 或 A2A，可以先理解核心概念和安全委托，再阅读对应
Binding 文档。

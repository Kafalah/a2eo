# A2EO 手册

本手册用于阅读和实现
A2EO。文档按"先理解问题，再理解执行规则，最后进行集成和验证"的顺序组织。

## 阅读路径

第一次接触项目时，建议依次阅读：

1.  `README.md`：了解项目用途、边界和源码组成。
2.  `PROTOCOL.md`：阅读完整协议定义。
3.  `docs/zh-CN/02-核心概念.md`：理解
    Operation、Delegation、Effect、Connector 等基本对象。
4.  `docs/zh-CN/03-Effect生命周期.md`：理解外部写操作的执行与恢复。
5.  `docs/zh-CN/04-安全身份与委托.md`：理解身份、委托和企业权限之间的关系。
6.  `docs/zh-CN/05-Connector开发.md`：了解如何接入 ERP、MES、WMS、TMS
    等系统。
7.  根据需要阅读 AIP、MCP 或 A2A 集成文档。
8.  `docs/zh-CN/10-一致性与测试.md`：了解如何验证实现。
9.  `docs/zh-CN/11-Connector一致性与FailureMatrix.md`：了解 Connector
    的故障测试要求。

## 文档类型

`PROTOCOL.md` 是协议主文档，说明实现必须遵守的行为。

`schemas/` 保存机器可读的数据结构定义。

`conformance/`
保存一致性规则和故障测试基线。文件名中的版本号用于机器清单和测试引用，不表示这些文件是历史文档。

`docs/zh-CN/`
是面向实现者和集成人员的中文手册。它解释协议如何工作，以及如何使用源码完成集成。

`bindings/*/README.md` 说明 AIP、MCP、A2A 与 A2EO Core 的映射边界。

## 规范用词

协议文档中的 MUST、MUST NOT、SHOULD 和 MAY 用于表示要求强度：

-   MUST：必须满足。
-   MUST NOT：禁止。
-   SHOULD：通常应满足，偏离时应有明确理由。
-   MAY：可选能力。

教程和说明文档尽量使用普通技术语言。只有在需要准确表达协议要求时使用这些规范词。

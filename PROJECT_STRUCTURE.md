# 项目结构

A2EO
仓库同时包含协议定义、参考实现、兼容层和一致性测试。目录按职责划分，不按具体产品或部署方式划分。

## 根目录

`README.md` 提供项目入口。

`PROTOCOL.md` 是完整协议定义。

`HANDBOOK.md` 说明文档阅读方式。

`SECURITY.md` 说明安全边界和部署注意事项。

`POSITIONING.md` 说明 A2EO 与 Agent 协议、企业系统之间的职责关系。

`pyproject.toml`、`requirements.txt` 和 `MANIFEST.in` 用于 Python
包安装和资源打包。

`LICENSE`、`NOTICE` 和 `COPYRIGHT` 保存许可证与版权信息。

## 协议与数据结构

`schemas/` 保存机器可读 Schema，包括消息、委托、Effect、Connector
Contract 和采购物流参考领域对象。

`conformance/` 保存协议不变量、Connector Failure Matrix
和当前一致性清单。这些文件用于验证实现是否保持协议语义。

## 核心实现

`governance/` 实现 Canonical Operation、Delegation 和企业授权相关模型。

`reliability/` 实现 Effect、Connector 执行、对账、补偿和人工处置。

`connectors/` 定义 Connector Contract、能力声明、SPI、SDK，并包含
ERPNext 和 Odoo 参考 Connector。

`hosted/` 保存 Binding
和可靠执行共同使用的任务、状态、存储和协议模型。该目录不是独立的 Hosted
产品。

`src/a2eo/` 保存通用协议工具、安全辅助模块和一致性测试工具。

## 协议兼容层

`bindings/aip/` 将 AIP 的可信身份和交互对象映射到 A2EO。

`bindings/mcp/` 将 MCP 工具调用映射到 A2EO 任务和执行流程。

`bindings/a2a/` 将 A2A 任务与消息模型映射到 A2EO。

Binding 只负责协议映射。企业权限、Effect 和 Connector 执行仍由 A2EO Core
处理。

## 测试

`tests/` 验证 Core、Binding、Connector、可靠执行和一致性规则。

测试不仅覆盖正常成功路径，也覆盖超时、响应丢失、重复对象、权限冲突、对账失败和补偿不确定等情况。

## 文档

`docs/zh-CN/` 是主要中文手册。

`docs/architecture.md` 说明系统结构。

`docs/security-model.md` 说明威胁和控制边界。

`docs/decisions.md` 记录仍然有效的主要设计决策。

`docs/use-case.md` 提供一个采购与物流参考场景。

`docs/references.md` 记录外部协议和标准参考来源。

## 依赖关系

核心执行方向可以概括为：

``` text
Binding 或原生调用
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

`conformance/` 和 `tests/` 从外部验证这条执行链，不参与业务调用本身。

# A2EO
   本项目是考虑到在AI Agent接入工业物流领域可能会遇到的不可预测的事件（如网络异常、重复下单）所引发的企业安全问题进行规范
它关注一个具体问题：当 Agent 创建采购单、修改库存、提交运输任务或执行其他会改变企业状态的操作时，如何确认权限、避免重复执行、处理网络异常，并保留可追踪的执行结果。
  本质是希望让 AI Agent 更安全、可靠、高效地执行真实企业操作
## A2EO 解决的问题

Agent 能调用 ERP API，不代表它能够安全地改变企业业务状态。

一个常见情况是：ERP 已经创建采购单，但响应在返回途中丢失。Agent 看到
timeout 后再次提交，就可能创建第二张采购单。

A2EO 为这类外部写操作建立稳定 Effect，并规定：

-   操作执行前必须确认身份、委托和企业权限。
-   外部调用前先记录 Effect。
-   timeout 不直接等同于失败。
-   是否可以重试取决于外部系统真实的幂等和查询能力。
-   结果无法自动确认时进入对账或人工处置。
-   撤销真实业务操作时，补偿本身也作为新的 Effect 处理。

## 与 AIP、MCP、A2A 的关系

``` text
Agent / Application
        |
        +-- AIP
        +-- MCP
        +-- A2A
        |
        v
      A2EO
        |
        v
    Connector
        |
        v
ERP / MES / WMS / TMS
```

AIP、MCP 和 A2A 负责各自的身份、工具、消息或任务交互。

A2EO
不替代这些协议。它负责这些交互进入真实企业写操作后的授权、执行和恢复。

## 源码组成

`PROTOCOL.md` 是完整协议定义。

`schemas/` 保存机器可读的数据结构。

`governance/` 保存 Canonical Operation、Delegation 和授权模型。

`reliability/` 保存 Effect、对账、补偿和人工处置实现。

`connectors/` 保存 Connector Contract、SPI、SDK 和参考 Connector。

`bindings/aip/`、`bindings/mcp/`、`bindings/a2a/` 保存协议兼容层。

`conformance/` 保存协议不变量和 Connector Failure Matrix。

`tests/` 验证协议和参考实现的主要行为。

`docs/zh-CN/` 是中文手册。

## 环境

需要 Python 3.11 或更高版本。

安装源码：

``` bash
python -m venv .venv
python -m pip install -U pip
python -m pip install -e .
```

运行测试：

``` bash
python -m pytest
```

详细步骤见 [快速开始](docs/zh-CN/01-快速开始.md)。

## 文档

建议先阅读：

1.  [协议定义](PROTOCOL.md)
2.  [项目总览](docs/zh-CN/00-项目总览.md)
3.  [核心概念](docs/zh-CN/02-核心概念.md)
4.  [Effect 生命周期](docs/zh-CN/03-Effect生命周期.md)
5.  [安全、身份与委托](docs/zh-CN/04-安全身份与委托.md)
6.  [Connector 开发](docs/zh-CN/05-Connector开发.md)

AIP、MCP、A2A 集成和一致性测试可继续从 [中文手册](docs/zh-CN/README.md)
阅读。

## 项目状态

A2EO 当前处于 Alpha 阶段。

它提供协议定义、Python 参考实现、AIP/MCP/A2A Binding、Connector
参考实现和一致性测试，但不声明生产就绪，也不声明获得任何 Agent 协议、ERP
厂商或安全标准的官方认证。

真实企业部署需要独立完成身份基础设施、密钥管理、数据库可靠性、权限治理、监控、备份和目标系统验证。

## License

项目采用 Apache License 2.0。

版权和归属信息见 `LICENSE`、`NOTICE` 和 `COPYRIGHT`。

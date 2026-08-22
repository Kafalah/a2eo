# A2EO 介绍与快速理解手册（中文）

**版本：v0.4.4-alpha / Python distribution：0.4.4a0**  
**项目：A2EO — Agent-to-Enterprise Operations**  
**定位：面向智能体与企业业务操作之间的可信执行与互操作层。**

## 1. A2EO 到底解决什么问题

A2EO 不试图解决“模型会不会调用 API”这个已经相对容易的问题，而关注一个更难的企业问题：**当 Agent 真正要改变 ERP、MES、WMS、TMS 等系统中的业务状态时，怎样保证这次操作是被授权的、可判定的、可恢复的、可审计的。**

最典型的异常并不是接口直接报错，而是：

```text
Agent 发起采购单创建
        ↓
ERP 已经提交成功
        ↓
网络超时 / 响应丢失 / Worker 崩溃
        ↓
本地只知道“没有收到成功响应”
        ↓
采购单到底创建了没有？
```

如果直接重试，可能创建重复采购单；如果直接记为失败，又可能与 ERP 中已经发生的事实冲突。

A2EO 将这种“外部事实未知”作为一等状态处理，而不是让 LLM 或普通重试逻辑猜测。

## 2. 一句话理解核心模型

```text
Natural Language
  -> Structured Intent
  -> Schema + Semantic Validation
  -> Trusted Identity / Delegation
  -> Authorization / Policy
  -> Human Approval if required
  -> Stable Effect
  -> Deterministic Connector Execution
  -> Evidence
  -> Reconciliation / Compensation / Exceptional Human Resolution
```

最重要的两条原则：

1. **Agent capability ≠ authorization。** Agent 会做某事，不等于企业授权它做。
2. **`RESERVED` = external outcome unknown。** 没有确认结果，不等于“什么都没发生”。

## 3. A2EO 与 AIP / A2A / MCP 的关系

A2EO **不是 AIP、A2A 或 MCP 的替代协议**。

```text
MCP       A2A       AIP       future bindings
 |         |         |              |
 +---------+---------+--------------+
                   |
                   v
                 A2EO
    企业操作语义 / 授权 / Effect / 恢复 / 证据
                   |
                   v
           Connector SPI / SDK
                   |
        ERP / MES / WMS / TMS / ...
```

可以把它们理解为不同层：

- AIP / A2A / MCP 等可以作为 Agent 侧的交互或 Binding surface；
- A2EO 负责把“要做什么企业操作”转化为可治理、可恢复的执行语义；
- Connector 负责把这些语义映射到具体企业系统。

因此长期原则是：**Core 定义 WHAT；Binding / Connector 定义 HOW。**

## 4. 为什么这个方向有潜在价值

企业 Agent 真正落地时，最危险的通常不是“回答错一句话”，而是错误地产生真实副作用，例如重复下单、错误取消、越权执行、超时后重复调用、把最终一致性系统里的暂时 NOT_FOUND 当作绝对不存在。

A2EO 当前已经把这些问题组织成可测试的工程对象：

- stable Effect identity；
- RESERVE -> INVOKE -> CONFIRM；
- timeout/response-loss 后的 reconciliation；
- operation-level Connector capability contract；
- Compensation-as-an-Effect；
- durable manual exceptional resolution；
- trusted delegation / policy / approval；
- evidence 与审计链路；
- 独立 Gate 和负向测试。

这使它有机会成为“Agent 到企业真实操作之间”的公共安全语义层，而不仅是某个物流 Demo。当前 Industrial & Logistics 是第一个验证 Domain Profile；未来是否扩展到制造、维护、采购、仓储、运输或其他 Enterprise Operations，应由现实 PoC 和官方证据驱动，而不是提前营销式宣布。

## 5. 10 分钟跑起来

环境：Python 3.11+。

```bash
git clone https://github.com/Kafalah/a2eo.git
cd a2eo
python -m venv .venv
```

激活虚拟环境：

```bash
# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

安装并运行：

```bash
python -m pip install -e .
a2eo happy
```

你应该看到包含 `result` 和 `audit` 的 JSON。它证明当前 Python 安装面和确定性参考场景能够运行，但**不证明任何真实 ERP Vendor 兼容性**。

继续查看：

```bash
a2eo all
a2eo --version
```

完整安装、离线环境、预期输出和故障排查请看：`docs/manuals/01-quickstart-zh-en.md`。

## 6. 如何读源码

第一次进入仓库，不建议从 `tests/` 或某个 Adapter 随机读起。推荐顺序：

1. `README.md` / 本手册：建立项目边界；
2. `docs/architecture.md`：理解分层；
3. `reliability/effects.py`：理解 Effect；
4. `connectors/capabilities.py` + `connectors/spi.py`：理解 operation-level contract；
5. `reliability/connector_runtime.py`：理解真实执行与补偿；
6. `reliability/manual_control.py`：理解异常人工处置；
7. `bindings/`：最后再看 AIP/A2A/MCP 如何映射进来；
8. `conformance/` + `tests/`：确认每个安全结论如何被验证。

## 7. 当前可验证范围

v0.4.4-alpha 保持三套独立 Gate：

- Core：85
- Enterprise Interop：72
- Integration：34
- Total：191

本版本主要是**中国本土化、AIP可信上下文与真实ERP验证版本**，不是为了增加新的核心状态或扩大协议兼容声明。v0.4.1 的 Connector Contract 与 v0.4.2 的 Compensation/Manual Resolution 仍作为当前有效安全基线继续使用。

## 8. 哪些话现在不能说

当前不能宣称：

- Production Ready / Stable / Certified；
- Full AIP / A2A / MCP conformance 或官方认证；
- SAP、用友、金蝶或其他 Vendor compatibility；
- Production IAM / HA / immutable enterprise audit；
- enterprise security certification；
- 可以无人监管地直接执行真实采购、支付或工业安全控制。

这些不是“功能以后一定会有”的承诺，而是需要未来现实证据后才能升级的 Claim。

## 9. 下一步阅读

- 快速运行：`docs/manuals/01-quickstart-zh-en.md`
- 架构：`docs/architecture.md`
- Connector：`docs/manuals/04-connector-development-guide-zh-en.md`
- 对账：`docs/manuals/05-reconciliation-saga-guide-zh-en.md`
- 补偿与人工异常处置：`docs/manuals/12-compensation-manual-resolution-v0.4.2-zh-en.md`
- 符合性测试：`docs/manuals/07-conformance-testing-guide-zh-en.md`
- 企业 PoC：`docs/manuals/08-hosting-poc-guide-zh-en.md`
- 完整导航：`HANDBOOK.md`

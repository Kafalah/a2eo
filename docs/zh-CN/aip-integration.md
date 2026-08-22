# AIP v2.1 Trust Context 与 A2EO v0.4.4

## 1. 定位

A2EO v0.4.4 采用：**AIP 深度绑定，MCP / A2A 保持兼容绑定。**

AIP 负责可信接入、身份与智能体互联上下文；A2EO 不重新实现 AIP Registry、CAI 证书体系或身份管理。A2EO 消费这些已经验证的事实，并把它们延伸到企业副作用执行。

```text
AIP identity / discovery / interaction
                ↓
          AIPTrustContext
                ↓
     A2EO Delegation / Policy
                ↓
       Stable Enterprise Effect
                ↓
    Connector / ERP / MES / WMS / TMS
                ↓
       Confirm / Reconcile / Audit
```

## 2. 版本不要混淆

v0.4.4 同时记录两个不同维度：

- `acps_release = "2.1.0"`：ACPs 社区发行版基线；
- `protocol_version = "02.01"`：AIP 交互规范文档 / 精确 Direct RPC wire subset 基线。

因此不要把 `2.1.0` 填进 AIP `protocolVersion` 字段，也不要把 `02.01` 当作整个 ACPs 社区发行版本号。

## 3. `AIPTrustContext`

```python
from bindings.aip import AIPTrustContext, TrustedACS

acs = TrustedACS.from_document(
    {
        "aic": "1.2.156....",
        "active": True,
        "protocolVersion": "02.01",
        "name": "采购智能体",
        "securitySchemes": {"mtls": {"type": "mutualTLS"}},
        "skills": [{"id": "purchase.create"}],
    },
    source="registry",
)

ctx = AIPTrustContext(
    authenticated_aic="1.2.156....",
    message_sender_id="1.2.156....",
    identity_verified=True,
    authentication_method="CAI/mTLS",
    cai_uri="acps://1.2.156....",
    transport_security="TLS1.3+mTLS",
    acs=acs,
)
ctx.validate()
```

### Fail-closed 条件

v0.4.4 会拒绝：

- identity 未经上游验证；
- `senderId` 与已验证 AIC 不一致；
- CAI URI 中的 AIC 与已验证 AIC 不一致；
- ACS `active=false`；
- ACS 的 AIC 与已验证主体不一致；
- 把直接 `/.well-known/agent-card.json` 当成默认可信身份来源；
- 把 ACPs `2.1.0` 错当成 AIP wire `protocolVersion`。

## 4. ACS Skills 不是权限

这是 v0.4.4 最重要的安全边界之一：

```text
ACS skill: purchase.create
          ≠
A2EO authorization: 可以为工厂A创建 50,000 CNY 以内的采购单
```

ACS 可以说明 Agent 的能力描述；A2EO 的企业授权必须来自可信服务端 delegation/policy。消息里自己携带一份 grant 或 capability 不能成为权威。

## 5. Channel

Trust Context 可记录 `direct-rpc`、`group`、`hybrid`、`mq-inbox`，用于统一审计和 Principal 投影。但 v0.4.4 对 AIP **精确 wire conformance** 的公开声明仍只覆盖现有 `ACPs-spec-AIP-v02.01` Direct RPC subset；Trust Context 支持某个 channel metadata，不等于 A2EO 已实现完整官方 Group/MQ SDK。

## 6. 与 MCP / A2A 的关系

- MCP：继续作为 Tool / Resource Binding，不把 A2EO 变成 MCP 授权协议。
- A2A：继续作为 Agent 协作 Binding，可把多 Agent 的企业副作用落到 A2EO Effect。
- AIP：国内首选 Binding，额外消费 AIC / CAI / ACS / interaction trust context。
- A2EO Core：保持协议中立，仍只负责企业 WHAT 与可靠执行语义。

## 7. 声明边界

本实现不是 AIP CA/Registry/身份服务，不签发 CAI，不声称通过 GB/Z 185 或任何 AIP 官方符合性认证。它是 A2EO 对 AIP 可信上下文的可测试消费层。

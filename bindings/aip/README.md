# AIP Binding — v0.4.5-alpha

这是 A2EO 面向中国开发者的优先 Binding。它的目标不是重新实现 AIP，而是**消费上游 AIP 已经建立的可信身份/互联上下文，并把它安全延伸到企业真实副作用执行。**

## 版本边界

- ACPs 社区映射基线：`2.1.0`
- AIP 交互 wire 映射：`ACPs-spec-AIP-v02.01` 已验证子集
- 这两个版本号含义不同，代码中分别记录 `acps_release` 与 `protocol_version`。

## v0.4.5 的 Trust Context v2

```text
AIP 已验证身份
  AIC / senderId / CAI / ACS provenance / channel
                ↓
          AIPTrustContext
                ↓
   bind_aip_enterprise_authority()
                ↓
服务端 delegation_ref / issuer / tenant / action / resource / amount
                ↓
        Authorization Decision
                ↓
 AIPEnterpriseAuthorityContext.evidence()
                ↓
       Effect execution_context
                ↓
         Audit / Reconciliation
```

## 安全不变量

1. `senderId` 必须与上游已验证 AIC 一致。
2. ACS 只有来自 Registry/Discovery 时才可作为可信身份元数据。
3. `ACS.skills` 永远是描述性信息，**Capability ≠ Authority**。
4. Agent 只能提交 `delegation_ref`；真正 Grant 必须从 A2EO 服务端可信存储解析。
5. 被拒绝的授权不能先创建真实外部 Effect。
6. Effect 一旦绑定执行上下文，同一个 `effect_key` 不允许换授权链重放。
7. Evidence 只保存非秘密投影，不保存 token、private key、client secret。

中文教程：[`../../docs/zh-CN/06-AIP集成.md`](../../docs/zh-CN/06-AIP集成.md)

> A2EO 当前不宣称 AIP 官方认证、GB/Z 185 符合性认证，也不提供 CA/Registry 的生产替代实现。

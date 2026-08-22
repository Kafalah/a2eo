# AIP Trust Context 不变量

这些规则约束 AIP 身份进入 A2EO 企业执行流程时的安全边界。

## 身份映射

1.  A2EO 接收上游已经验证的 AIC，不负责签发或独立认证 AIC、CAI。
2.  AIP wire `senderId` MUST 与上游已经认证的 AIC 一致。
3.  源码中的 `a2eo-cai://{AIC}` 是 A2EO 自己的实验性引用格式，MUST NOT
    描述为 ACPs 标准 CAI URI。
4.  与安全有关的 ACS metadata 必须来自配置的可信 Registry 或 Discovery
    来源，并且处于有效状态。

## Canonical Operation 与租户

5.  一次具体写操作必须使用单一 Canonical Operation 表示，包含
    task、tenant、action、resource、金额维度和真实 Connector payload。
6.  授权、Effect 和 Connector 必须使用同一个 Canonical
    Operation。授权参数和真实 payload MUST NOT 独立变化。
7.  Task tenant、Authority/Canonical Operation tenant 和 Delegation
    tenant 必须一致。
8.  金额必须有限且非负。存在金额时必须有三位货币代码。payload
    顶层金额和币种存在时必须与授权值一致。

## 能力与权限

9.  ACS skills 和 capabilities 只作为能力信息，MUST NOT
    直接成为企业权限。
10. 企业权限必须通过引用从 A2EO 可信服务端 Delegation 或 Policy
    状态解析，不能接受消息自带 Grant 作为权限来源。
11. Canonical Operation 必须检查
    tenant、action、resource、amount、currency 和 expiry 等约束。

## 执行与证据

12. 已验证 AIP 身份、Canonical Operation
    和企业授权结果必须形成经过清洗的 Effect execution context。
13. 授权证据与持久化 Canonical Operation 必须使用同一个 operation hash。
14. 授权被拒绝时 MUST NOT reserve 或调用外部写操作。
15. 同一 effect key 对应不同请求或不同授权上下文时 MUST 拒绝。
16. 已绑定 authority context 的 Effect MUST NOT 通过
    `execution_context=None` 降级重放。
17. 审计和 Effect 证据 MUST NOT 包含私钥、access token、client secret
    或等价凭据。
18. ACPs release 与 AIP interaction protocol version
    必须作为不同字段表达，不能混为同一个版本号。

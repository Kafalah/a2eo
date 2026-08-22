# 06｜AIP 集成：Trust Context v2

## 版本说明

A2EO v0.4.5 的 ACPs 生态映射基线为 **ACPs community v2.1.0**；AIP 交互 wire 映射仍明确锁定 `ACPs-spec-AIP-v02.01` 已验证子集。这两个版本号分开记录，避免把社区发行版与线协议版本混为一谈。

官方项目：`https://github.com/AIP-PUB/ACPs-community`

## A2EO 消费什么

`AIPTrustContext` 接收已经由上游可信边界验证完成的结果：

- authenticated AIC；
- wire `senderId`；
- identity_verified；
- authentication method；
- 可选 **A2EO 实验性 CAI reference URI**（`a2eo-cai://{AIC}`，不是 ACPs 官方 URI scheme）；
- channel（direct-rpc / group / hybrid / mq-inbox）；
- Registry/Discovery 来源的可信 ACS 投影。

A2EO **不负责**签发 AIC/CAI、不运行 CA、不重新实现 Registry。

## v0.4.5 的关键升级

0.4.4 主要证明“可信 AIP 身份可映射为 A2EO Principal”。0.4.5 进一步引入 `AIPEnterpriseAuthorityContext`：

```text
AIP Trust Context
        ↓
A2EO Principal
        ↓
Canonical Operation
(task / tenant / action / resource / money / exact payload)
        ↓
server-side delegation_ref
        ↓
Authorization Decision on the same operation hash
        ↓
Effect request + execution_context
        ↓
Audit / Evidence
```

`bind_aip_enterprise_authority()` 会产生一次具体授权上下文。ACS skill 不参与授权放行。

## 最小代码

```python
from bindings.aip import AIPTrustContext, bind_aip_enterprise_authority
from governance.operation import CanonicalOperation

trust = AIPTrustContext(
    authenticated_aic=AIC,
    message_sender_id=AIC,
    identity_verified=True,
    authentication_method="CAI/mTLS",
    # A2EO 自己的实验引用，不是 ACPs 官方 CAI URI：
    cai_uri=f"a2eo-cai://{AIC}",
)

operation = CanonicalOperation.build(
    store,
    task_id=task_id,
    tenant_id="factory-cn",
    action="purchase_order.create",
    resource_id="cn/factory-a/PO/001",
    amount="5000.00",
    currency="CNY",
    payload=erpnext_purchase_order_payload,
)

authority = bind_aip_enterprise_authority(
    store, delegation_ref="grant-001", trust_context=trust, operation=operation,
)
print(authority.evidence())
```

真实执行可使用 `create_purchase_order_with_aip_trust()`，它会把清洗后的 Evidence 固定在 Effect Reservation 中。


## Canonical Operation 安全边界

0.4.5 最终修订后，授权参数与真实 Connector payload 不再是两套独立输入。`CanonicalOperation` 同时封装 Task、tenant、action、resource、金额/币种与 **真正发送给 ERP/MES/WMS 的 payload**，并生成一个稳定 `operation_hash`。授权 Evidence 与 Effect request 必须指向同一个 hash。

同时强制：

- `Task tenant == Authority tenant == Delegation tenant`；
- 金额必须 finite 且非负；金额存在时币种必须为三字母代码；
- payload 顶层若带 `amount/currency`，必须与授权金额/币种一致；
- 已绑定 authority context 的 Effect 不能通过 `execution_context=None` 降级重放。

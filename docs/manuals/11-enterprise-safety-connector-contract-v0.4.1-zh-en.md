# 11 — Enterprise Safety & Connector Contract v0.4.1 / 企业安全与 Connector 契约

## 1. 为什么从 Connector-wide 改成 Per-operation

v0.4 的 `ConnectorDescriptor.capabilities` 适合最小验证，但现实企业系统经常出现：

- `purchase_order.create` 支持稳定 Idempotency Key；
- `purchase_order.cancel` 只能按单号查询，不能安全重放；
- `goods_receipt.record` 甚至没有按外部 effect key 查询能力。

因此 v0.4.1 的规则是：**恢复保证属于具体 operation，不属于整个 Connector。**

兼容层仍允许旧 Connector 暂时提供全局 `capabilities`，但新 Connector SHOULD 使用 `operation_contracts`，Runtime 只通过 `descriptor.safety_for(operation)` 取保证。

## 2. 五个恢复保证

每个 mutation operation 明确声明：

```text
supports_stable_idempotency_key
supports_lookup_by_effect_key
supports_compensation
supports_dry_run
not_found_proves_no_effect
```

最后一个最容易误解。普通 `lookup()` 返回 `NOT_FOUND` 可能只是：

- 索引延迟；
- 读副本延迟；
- 上游请求仍在处理中；
- 查询字段与真正写入键不完全一致。

所以 **lookup support ≠ absence proof**。

`not_found_proves_no_effect=true` 是非常强的保证：Connector 明确承诺此 `NOT_FOUND` 足以证明原 mutation 没发生、也不会晚到提交。没有这项保证且没有稳定幂等时，A2EO 不自动重试。

## 3. 三类恢复路径

### A — Stable idempotency

```text
RESERVED + unknown
→ same stable effect key
→ safe retry/dedupe
```

### B — Lookup but no stable idempotency

```text
RESERVED
→ lookup
→ FOUND: confirm local ledger
→ UNKNOWN: human intervention
→ NOT_FOUND:
   - proves_no_effect=true: retry may be allowed
   - otherwise: human intervention
```

### C — No lookup and no idempotency

```text
RESERVED
→ MANUAL_REVIEW
→ DO NOT RETRY / DO NOT COMPENSATE automatically
```

## 4. Known rejection 与 Unknown outcome 必须分开

`ConnectorOutcome.REJECTED` 只用于 Connector 能明确证明“这次 mutation 没发生”的结果，例如业务校验在写入前拒绝。

以下情况不能伪装成 `REJECTED`：

- timeout；
- connection reset；
- HTTP 5xx after request；
- response body 丢失；
- client crash after server commit；
- malformed/partial response。

这些都属于 external outcome unknown，Effect 继续保持 `RESERVED`，等待 reconciliation。

## 5. 人工安全逻辑：少而硬

v0.4.1 不采用“所有操作都人工确认”。人工介入只在自动安全无法证明时触发。

`human.intervention_required` 会给出：

- code；
- summary；
- required_action；
- `DO_NOT_RETRY_OR_COMPENSATE_UNTIL_RESOLVED`；
- connector/operation evidence。

人工关闭 ambiguous effect 不能接收请求体自报的 `operator_id` 作为权限依据。调用方必须先由可信 Authentication / IAM / control-plane 层形成：

```text
TrustedHumanAuthority
├─ authenticated_operator_id
├─ tenant_id
├─ allowed_actions
└─ authn_context
```

Runtime 再校验 tenant 一致、显式包含 `resolve_ambiguous_external_effect` 权限，并要求 `evidence_ref`。如果确认外部 effect 已发生，还必须有 `external_ref`。

这里与 Agent Identity 的原则一致：**一个字符串 Claim 不是 Trusted Identity，也不是 Authorization。** `TrustedHumanAuthority` 当前是认证层输出契约，并不声称 v0.4.1 已实现生产 OIDC/IAM。

如果人工确认“没发生”，旧 effect 被关闭为 `FAILED`，**不会自动原地重放**。后续是否重新下单/重新预订由新的显式业务决策触发，这样人工判断不会偷偷变成永久的 replay permission。

## 6. SDK 约束

`EnterpriseConnectorBase` 与 `HTTPEnterpriseConnector` 均坚持：

> Connector SDK 不做隐藏 mutation retry。

网络层只负责一次调用和结构化返回。是否可 retry/reconcile 由拥有 durable Effect Ledger 和 trusted operation contract 的 Runtime 决定。

另外，`ConnectorResult.retry_safe` 仅作为 v0.4 兼容字段保留，Runtime **禁止**用它提升权限。

Python 直接构造的 `ConnectorDescriptor` 与 JSON Contract 使用同一 fail-closed 边界：未知 `contract_version`、未知 `system_type`、缺失 operation contract 或 machine contract 中的未声明字段都拒绝加载，避免 Schema 严格而 SDK 宽松。

## 7. External Sandbox

`external_sandbox/app.py` 是真实 HTTP/process boundary + SQLite 持久副作用的测试工具，可制造：

- response loss after commit；
- timeout after commit；
- error before commit；
- definitive rejection；
- lookup FOUND / NOT_FOUND；
- compensation；
- dry-run。

它用于验证 crash window，不代表 SAP、用友、金蝶或任何真实 ERP。

## 8. 企业接入时真正要问的 Contract 问题

对每一个 operation 单独问：

1. 是否接受 caller-provided stable idempotency key？作用域和保留时长多久？
2. timeout 后能否按同一个 effect key 查询？
3. `NOT_FOUND` 是实时主库事实、最终一致索引，还是“暂时没查到”？
4. 原请求仍在处理中时，lookup 会返回什么？
5. cancel/compensation 是同步成功、异步受理还是 best effort？
6. dry-run 是否与 live validation 使用同一套业务规则？
7. 哪些拒绝能严格证明“没有发生任何外部副作用”？
8. 人工查单时可使用哪些 stable reference / audit reference？

答案应进入 Connector Contract 和 Validation Pack，而不是只写在会议纪要里。

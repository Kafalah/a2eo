# Enterprise Interop v0.4 / 企业互操作开发手册

## 1. 这次真正解决什么 / What this increment solves

v0.4 第一批施工不扩业务对象，而是把 v0.3 已有的安全执行链向真实企业系统推进：**AIP exact wire subset → trusted AIC → Delegation → Connector SPI → Shadow/Live boundary → Reconciliation → Evidence**.

## 2. Connector SPI / 连接器服务接口

`ConnectorDescriptor` 是连接器进入 runtime 的合同。最重要的不是“能调用哪个 API”，而是它必须诚实声明恢复能力：stable idempotency、lookup、compensation、dry-run。

`EnterpriseConnectorBase` 默认 **fail closed / 失败关闭**：声明支持某能力却没有实现，对应方法会抛出 `ConnectorContractError`，而不是悄悄降级为不安全行为。

## 3. Shadow Mode / 影子模式

`shadow_execute_connector()` 只允许两条路径：

```text
supports_dry_run = true  -> connector.dry_run() -> evidence
supports_dry_run = false -> proposal only       -> evidence
```

它没有 live `execute()` fallback。这样第一批企业 PoC 可以对比 Agent 提议、企业现有系统结果和人工决策，而不产生真实业务副作用。

## 4. Reconciliation / 对账

`reconcile_connector_effect()` 直接读取 connector capability：

```text
lookup absent -> MANUAL_REVIEW
FOUND         -> CONFIRMED
NOT_FOUND + stable key -> RETRY_ALLOWED
NOT_FOUND + no stable key -> MANUAL_REVIEW
UNKNOWN       -> MANUAL_REVIEW
```

这修复了 v0.3 delegated execution 中 `downstream_retry_safe=True` 被写死的风险。

## 5. AIP identity / AIP 身份

AIP v02.01 Message 的 `senderId` 对应 AIC，但 A2EO 把它当作 **wire claim / 线级声明**，不是授权事实。Runtime 需要来自可信认证层的 `authenticated_aic`，两者必须完全相等后，才将 AIC 映射为 Delegation subject。

目前这里只实现 **binding contract / 映射合同**，没有伪造 CAI/mTLS 企业 IAM。生产认证仍是 P0/P2 后续工程。

## 6. Exact AIP wire subset / AIP 精确线级子集

`bindings/aip/wire_v0201.py` 覆盖 direct RPC 的最小可执行集合：Message、TaskCommand、TaskResult、TaskStatus、Product、DataItem、RpcRequest/RpcResponse。

它明确不覆盖全部 Streaming、Notification、Group/MQ，也没有声称官方 certification/conformance。

## 7. Sandbox / 沙箱

`ERPSandboxConnector`, `WMSSandboxConnector`, `TMSSandboxConnector` 只用于：

- SPI contract 验证；
- crash/replay/reconciliation 测试；
- Shadow Mode PoC；
- 企业访谈前的流程演练。

它们不代表任何真实厂商 API 兼容性。

## 8. Gate / 验证

```bash
python scripts/run_core_gate.py
python scripts/run_enterprise_interop_gate.py
bash scripts/run_integration_gate.sh
```

v0.4 baseline: **85 + 27 + 24 = 136**.

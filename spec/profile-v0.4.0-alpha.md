# A2EO Core Profile v0.4.0-alpha — Enterprise Interop Increment

Status: **Experimental Alpha / 实验性 Alpha**

v0.4.0-alpha inherits the v0.3.0-alpha Core business semantics. This increment does not broaden the reference use case; it adds normative enterprise-interoperability rules required to connect the existing procurement/logistics lifecycle to real systems safely.

## 1. Scope / 范围

Reference use case remains **Industrial Emergency Spare-Part Procurement & Logistics Coordination / 工业紧急备件采购与物流协同**.

Core continues to define **WHAT must be true**. AIP/A2A/MCP bindings and ERP/WMS/TMS connectors define **HOW it is transported or executed**.

## 2. Enterprise Connector requirements / 企业连接器要求

An enterprise connector that can cause an external mutation **MUST** declare:

- `connector_id` and `system_type`;
- supported operation names;
- `supports_stable_idempotency_key`;
- `supports_lookup_by_effect_key`;
- `supports_compensation`;
- `supports_dry_run`.

A runtime **MUST NOT** infer stable replay safety from connector type, successful historical calls, or model judgment.

If stable idempotency is not declared, a replayed `RESERVED` effect **MUST NOT** be blindly re-issued. If lookup is available, reconciliation is required first; if lookup is unavailable, the runtime **MUST fail closed to manual review**.

## 3. Shadow Mode / 影子模式

Shadow Mode exists to validate proposed Agent actions against enterprise reality before live autonomy.

A Shadow execution **MUST NOT** invoke the connector's live mutation method. It MAY call a connector's declared non-mutating `dry_run()` capability. If no dry-run exists, it MUST remain proposal-only and record evidence.

Shadow evidence SHOULD include connector id, operation, stable effect key, whether dry-run was performed and deterministic result data sufficient for comparison with the human/existing system decision.

## 4. AIP identity to Delegation / AIP 身份到委托授权

For an AIP message, `senderId` is a wire-level identity claim. It **MUST NOT** by itself become trusted A2EO authority.

Before delegation evaluation:

1. a trusted AIP authentication layer resolves the authenticated AIC;
2. the runtime verifies `message.senderId == authenticated AIC`;
3. only that authenticated AIC is used as `delegate_agent_id` / delegation subject;
4. the trusted A2EO delegation resolver still checks tenant, action, resource, amount, currency, expiry and revocation.

A mismatch **MUST fail closed before delegation evaluation**.

## 5. AIP v02.01 direct-RPC binding subset / AIP v02.01 直连 RPC 子集

The executable v0.4 binding validates the official v02.01 subset needed for direct Task interaction:

- Message fields: `type`, `id`, `sentAt`, `senderRole`, `senderId`, optional `mentions`, `dataItems`, `groupId`, `sessionId`;
- `TaskCommand` with official command enum;
- `TaskResult`, `TaskStatus`, `Product`, `DataItem`;
- JSON-RPC 2.0 `RpcRequest` with method exactly `rpc` and `params.command`;
- `RpcResponse` result/error envelope.

This subset **MUST NOT** be described as full AIP wire-level conformance. Streaming, notification, group/MQ and official test-vector verification remain separate work items.

## 6. Conformance / 符合性

v0.4 adds a separate Enterprise Interop Gate. Existing Core and Integration gates remain isolated.

Each normative enterprise interop invariant has machine tests under `tests/test_*_v04.py`.

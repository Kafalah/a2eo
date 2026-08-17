# A2EO v0.4.0-alpha Release Notes / 版本说明

## Theme / 主题

**Enterprise Interop / 企业互操作** — first executable increment.

## Implemented / 已实现

- Official AIP `ACPs-spec-AIP-v02.01` direct-RPC exact subset validator/builder.
- Trusted AIC-to-delegation subject mapping with sender impersonation rejection.
- Vendor-neutral `EnterpriseConnector` SPI and Python SDK base.
- ERP/WMS/TMS deterministic sandbox connectors.
- Shadow Mode that never falls back to live mutation.
- Connector-aware reconciliation.
- v0.3 replay-safety bug fix: delegated execution derives retry safety from explicit connector capability instead of hard-coded `True`.
- 27 Enterprise Interop machine tests and separate gate.

## Tested / 已测试

- Core Gate: 85/85 PASS.
- Enterprise Interop Gate: 27/27 PASS.
- Integration suites: 24/24 PASS when run as their two isolated suites.
- Total verified baseline: 136 tests.

## Exact AIP status / AIP 精确映射状态

Implemented and tested: v02.01 Message/TaskCommand/TaskResult/TaskStatus/Product/DataItem and direct JSON-RPC `rpc` subset.

Not verified: full Streaming, Notification, Group/MQ behavior, complete official reference implementation parity, official test vectors or certification. **Do not claim full AIP wire-level conformance.**

## Enterprise limitations / 企业限制

The connector sandboxes are vendor-neutral. No SAP/用友/金蝶/WMS/TMS vendor API is claimed. Trusted AIC is accepted as an input from a future authentication layer; production CAI/mTLS/OIDC/IAM remains unimplemented.

# A2EO v0.4.4-alpha Handbook / 手册入口

v0.4.4 起，**中文是第一文档语言，英文保持完整兼容入口**。新人不需要先读规范。

## 中国开发者：10-minute path

1. [`README.md`](README.md) — 30 秒理解为什么 timeout 不能直接 retry。
2. [`docs/zh-CN/quickstart.md`](docs/zh-CN/quickstart.md) — 安装、CLI、三个 Gate。
3. [`docs/zh-CN/concepts.md`](docs/zh-CN/concepts.md) — Effect / RESERVED / reconcile / delegation / compensation。
4. [`docs/zh-CN/aip-integration.md`](docs/zh-CN/aip-integration.md) — AIP v2.1 Trust Context 边界。
5. [`docs/zh-CN/erpnext-demo.md`](docs/zh-CN/erpnext-demo.md) — 第一个真实 ERP Connector 与 response-loss Demo。

## English path

- [`README.en.md`](README.en.md)
- [`docs/en/quickstart.md`](docs/en/quickstart.md)
- [`docs/en/aip-integration.md`](docs/en/aip-integration.md)
- [`docs/en/erpnext-demo.md`](docs/en/erpnext-demo.md)

## Architecture / reviewer path

- [`POSITIONING.md`](POSITIONING.md) — ownership boundaries.
- [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) — repository map.
- [`docs/execution-safety-model-zh-en.md`](docs/execution-safety-model-zh-en.md) — execution safety.
- [`conformance/aip-trust-context-invariants-v0.4.4-alpha.md`](conformance/aip-trust-context-invariants-v0.4.4-alpha.md) — AIP trust invariants.
- [`conformance/erpnext-reference-invariants-v0.4.4-alpha.md`](conformance/erpnext-reference-invariants-v0.4.4-alpha.md) — ERPNext reference connector safety.
- [`SECURITY.md`](SECURITY.md) — security boundary.

## Connector author path

Read the Connector SPI/SDK and per-operation contract before writing vendor code:

- `connectors/spi.py`
- `connectors/capabilities.py`
- `connectors/sdk.py`
- `connectors/erpnext.py` — first real reference implementation
- `reliability/connector_runtime.py`

The core rule is simple: **never upgrade retry safety from an optimistic response or from a capability description.** Recovery guarantees belong in a reviewed Connector Contract.

## Release / reviewer path

```bash
python scripts/run_core_gate.py
python scripts/run_enterprise_interop_gate.py
bash scripts/run_integration_gate.sh
python scripts/check_release_consistency.py
```

Target: **85 Core + 72 Enterprise Interop + 34 Integration = 191 tests**.

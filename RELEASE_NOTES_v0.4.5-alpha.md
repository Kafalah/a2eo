# A2EO v0.4.5-alpha — Chinese Documentation & AIP Trust Release

发布日期目标：2026-08  
状态：Experimental Public Alpha

## 这一版解决什么

v0.4.5 不继续横向增加协议或第二个 ERP Connector，而是集中解决两个实际问题：

1. **中国开发者是否只读中文就能完整理解并跑通 A2EO。**
2. **AIP 已验证的可信身份是否能安全地延伸到本次企业操作的委托、授权、Effect 与审计证据。**

## 中文开发者体验

- `README.md` 继续作为中文主入口；
- `docs/zh-CN/` 建立 00–13 的完整中文学习路径；
- 历史中英混排文档保留以兼容旧链接，但退出主路径；
- `bindings/aip`、`bindings/mcp`、`bindings/a2a` README 改为中文优先；
- 新增 `a2eo doctor` 中文环境诊断；
- 新增 `a2eo cn-quickstart` 零外部依赖的 10 分钟完整闭环；
- 新增跨平台 `python scripts/run_release_gate.py`，不要求 Bash。

## AIP Trust Context v2

新增：

- `AIPEnterpriseAuthorityContext`
- `bind_aip_enterprise_authority()`
- `create_purchase_order_with_aip_trust()`

执行链变为：

```text
AIP verified identity
→ A2EO Principal
→ server-side delegation
→ concrete authorization decision
→ Effect execution_context
→ external operation
→ audit/evidence
```

### 新不变量

- ACS skills/capabilities 永远不自动成为企业权限；
- 被拒绝的授权不会先 RESERVE 外部 mutation；
- Effect 可以持久化经过清洗的 Trust/Delegation/Authorization Context；
- 同一个 effect key 不能在不同 execution/authority context 下重放；
- Evidence 不保存 private key、token、client secret 等凭据材料；
- `acps_release=2.1.0` 与 `protocol_version=02.01` 继续严格分开。

## Effect 数据模型

Effect ledger 新增：

- `execution_context_json`
- `execution_context_hash`

`schemas/effect-record.schema.json` 同步扩展。

## 兼容性策略

- AIP：Trust Context / Enterprise Authority 为主推进方向；
- MCP：兼容维护；
- A2A：兼容维护；
- ERPNext：保留 v0.4.4 的真实参考 Connector 与 response-loss Demo；
- 本版不新增 Odoo/SAP/MES Connector。

## 验证基线

- Core：88
- Enterprise Interop：87
- Integration：34
- Total：209 tests

这些是 A2EO 项目自身的回归/一致性证据，不是 AIP 官方认证、ERPNext 厂商认证、GB/Z 185 认证或生产认证。


## Final security revision

- Authorization 与真实 Connector payload 统一绑定为同一个 **Canonical Operation**，并以 operation hash 同时进入 Effect request 与 authorization evidence。
- 强制 `Task tenant == Authority tenant == Delegation tenant`。
- authority-bound Effect 禁止通过 `execution_context=None` 降级重放。
- 金额使用十进制安全校验：拒绝 NaN/Infinity、负数，并校验 payload 金额/币种与授权维度一致。
- `cai_uri` 明确为 A2EO 实验映射 `a2eo-cai://{AIC}`；ACPs 官方 v02.01 定义 CAI 证书，但未定义 `acps://` CAI URI scheme。

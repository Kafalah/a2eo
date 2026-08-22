# Compatibility Matrix / 兼容状态 — v0.4.5-alpha

> The version on an underlying mapping/invariant identifies the version in which that contract was introduced. v0.4.5 does not mechanically rename unchanged protocol/schema baselines. / 下表中的历史版本号表示对应契约首次建立的版本；v0.4.5 不会为了表面统一而重命名未发生语义变化的规范资产。

| Layer | Current status | Claim boundary / 声明边界 |
|---|---|---|
| A2EO implementation | **0.4.5a0 / Experimental Alpha** | China-first AIP + ERP reality-validation release; not Stable or Production Ready. |
| Industrial & Logistics Profile | **0.2.0-alpha compatibility identity** | First domain profile; not a permanent scope ceiling. |
| AIP / ACPs | **Exact wire subset + Trust Context** | ACPs ecosystem mapping `2.1.0`; exact interaction wire remains `ACPs-spec-AIP-v02.01` Direct RPC subset. Full Group/MQ/streaming/official certification is Not Verified. |
| AIP Identity | **Trust Context consumption** | verified AIC must match wire `senderId`; optional A2EO experimental CAI reference URI (not ACPs-standardized) and trusted Registry/Discovery ACS are bound fail-closed. A2EO does not issue/verify CAI certificates itself. |
| A2A | **Executable Alpha Adapter** | no complete certification/conformance claim. |
| MCP | **Executable Alpha Tool Binding** | minimal tool subset only; no complete certification claim. |
| Enterprise Connector | **SPI/SDK + Sandbox + ERPNext reference** | real ERPNext Purchase Order REST connector ships; no ERPNext official certification and no SAP/用友/金蝶 compatibility claim. |
| Shadow Mode | **Implemented / Tested** | runtime avoids live mutation; real-system dry-run truth still depends on Connector evidence. |
| Reconciliation | **Implemented / Tested** | FOUND/NOT_FOUND/UNKNOWN with capability-driven retry/manual decisions. |
| Compensation | **Implemented / Tested** | first-class compensation Effect with independent recovery guarantees. |
| Durable manual resolution | **Implemented / Tested** | exceptional path only; not a substitute for normal approval workflows. |
| Production IAM / HA / immutable audit | **Not Verified** | requires real enterprise infrastructure and evidence. |

Machine-readable AIP exact subset baseline remains `bindings/aip/exact-wire-mapping-v0.4.0-alpha.json` because its exact-wire scope did not change in v0.4.5.

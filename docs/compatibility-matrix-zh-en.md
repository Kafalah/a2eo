# Compatibility Matrix / 兼容状态 — v0.4.3-alpha

> The version on an underlying mapping/invariant identifies the version in which that contract was introduced. v0.4.3 does not mechanically rename unchanged protocol/schema baselines. / 下表中的历史版本号表示对应契约首次建立的版本；v0.4.3 不会为了表面统一而重命名未发生语义变化的规范资产。

| Layer | Current status | Claim boundary / 声明边界 |
|---|---|---|
| A2EO implementation | **0.4.3a0 / Experimental Alpha** | Publication-closure release; not Stable or Production Ready. |
| Industrial & Logistics Profile | **0.2.0-alpha compatibility identity** | First domain profile; not a permanent scope ceiling. |
| AIP / ACPs | **Implemented exact subset** | `ACPs-spec-AIP-v02.01` direct `rpc` Message/Task subset is executable and tested; streaming/notification/group-MQ/full official vectors are Not Verified. |
| AIP Identity | **Mapped / partial implementation** | trusted `authenticated_aic` must match wire `senderId` before Delegation; CAI/mTLS authentication itself is not Production IAM. |
| A2A | **Executable Alpha Adapter** | no complete certification/conformance claim. |
| MCP | **Executable Alpha Tool Binding** | minimal tool subset only; no complete certification claim. |
| Enterprise Connector | **SPI/SDK + Sandbox** | vendor-neutral contracts/reference sandboxes; no SAP/用友/金蝶 or other vendor compatibility claim. |
| Shadow Mode | **Implemented / Tested** | runtime avoids live mutation; real-system dry-run truth still depends on Connector evidence. |
| Reconciliation | **Implemented / Tested** | FOUND/NOT_FOUND/UNKNOWN with capability-driven retry/manual decisions. |
| Compensation | **Implemented / Tested** | first-class compensation Effect with independent recovery guarantees. |
| Durable manual resolution | **Implemented / Tested** | exceptional path only; not a substitute for normal approval workflows. |
| Production IAM / HA / immutable audit | **Not Verified** | requires real enterprise infrastructure and evidence. |

Machine-readable AIP exact subset baseline remains `bindings/aip/exact-wire-mapping-v0.4.0-alpha.json` because its exact-wire scope did not change in v0.4.3.

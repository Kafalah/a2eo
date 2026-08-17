# A2EO v0.3.0-alpha Release Notes / 版本说明

## Theme / 主题

**Trusted cross-enterprise execution foundations / 跨企业可信执行基础**

This release shifts the project from protocol-demo interoperability toward the controls required before real ERP/WMS/TMS side effects can be considered.

## Major additions / 主要新增

- Trusted `delegation_ref` model with tenant/subject/action/resource/amount/currency/expiry/revocation checks.
- Deterministic Connector Contract for ERP/TMS-style adapters.
- Connector recovery capability classification.
- External effect reconciliation (`FOUND`, `NOT_FOUND`, `UNKNOWN`).
- Integrated delegated execution path combining authorization, fencing, side-effect ledger and connector invocation.
- AIP official architecture mapping updated from current OpenAtom/AtomGit public material.
- Full bilingual manuals bundled in `docs/manuals/`.
- 23 new Core tests; total verification baseline 109 tests (85 Core + 24 Integration).

## Important limitations / 重要限制

- No real vendor ERP/WMS/TMS API is connected.
- AIP mapping is not yet exact wire-level conformance.
- Development identity/auth is not enterprise IAM.
- No real payment or direct production control.
- A real open-source license still needs to be chosen before public release.

# A2EO Verification Reports / 验证报告

`reports/` distinguishes **historical narrative engineering records** from **current release execution evidence**.

- Historical Markdown reports are retained for engineering context and are not rewritten to impersonate a newer run.
- Raw gate/build/hash logs from v0.4.2 are not carried forward as v0.4.3 evidence.
- Current v0.4.3 gate/build/static-audit logs are regenerated from the final v0.4.3 tree.
- `publication-audit-v0.4.3-alpha.txt` is the reproducible source-tree hygiene check used by CI.
- Public CI on the exact published commit remains authoritative for the final public release decision.

Do not infer a current release claim from an older report merely because the project name is A2EO.

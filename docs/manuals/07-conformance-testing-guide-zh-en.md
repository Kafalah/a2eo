# Conformance Testing / 符合性测试

A2EO tests are organized around invariants and release boundaries rather than demo feature count.

```text
Normative / safety rule
        |
        v
Invariant / contract
        |
        v
Focused positive + negative regression test
        |
        v
Independent release gate
```

## Current gates / 当前 Gate

v0.4.3-alpha keeps three independently invokable gates:

```bash
python scripts/run_core_gate.py                 # 85
python scripts/run_enterprise_interop_gate.py   # 51
bash scripts/run_integration_gate.sh             # 34
```

Total: **170 tests**.

`python scripts/check_release_consistency.py` separately verifies release/version/publication metadata. `scripts/run_release_gate.sh` is a convenience wrapper only; it does not erase the independent boundaries.

## Why negative tests matter / 为什么负向测试重要

The project intentionally tests timeout-after-commit, response loss, fake/weak NOT_FOUND, duplicate/stable-key conflicts, stale workers, compensation ambiguity, tenant/operator authority and process lifecycle. These are not edge decoration; they are the reason a trusted execution layer exists.

## Process suites / 进程型测试

Integration suites start real local HTTP processes. Each suite must have a bounded timeout and leave no child process residue after completion. A PASS assertion count without healthy process teardown is not considered a healthy Integration result.

Current manifest: `conformance/manifest-v0.4.3-alpha.json`.

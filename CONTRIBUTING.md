# Contributing to A2EO / 贡献指南

Thank you for contributing. A2EO prioritizes **safety, protocol clarity, reproducibility, enterprise reality and honest claim boundaries** over feature count.

## Fast path for a first contribution / 第一次贡献

1. Fork/clone the repository and create a focused branch.
2. Install development requirements: `python -m pip install -r requirements-dev.txt`.
3. Make one coherent change with the relevant tests/docs.
4. Run the affected gate; before final submission, run all release checks shown below.
5. Open a PR using the repository template and explain the safety/claim impact.

Documentation fixes and negative regression tests are valuable first contributions.

## Choose the right entry point / 先选正确入口

- reproducible bug → Bug Issue Form;
- normative/profile change → Protocol / Profile Proposal;
- real Connector/ERP behavior → Enterprise Reality / Connector form;
- open-ended architecture question → GitHub Discussion once enabled;
- security vulnerability → **private reporting under `SECURITY.md`**, never public exploit details.

## Engineering invariants / 工程底线

1. Keep Core vendor/transport neutral: **Core defines WHAT; Binding/Connector defines HOW**.
2. Do not let agent-supplied claims become trusted identity, delegation, approval or recovery guarantees.
3. Treat uncertain external side effects as unknown; never add blind replay to make a test pass.
4. Forward-operation recovery guarantees do not automatically apply to compensation.
5. Add positive and negative/adversarial regression tests for security/reliability changes.
6. Update relevant spec/schema/manual/changelog when behavior changes.
7. Do not claim vendor compatibility, official certification, production readiness or full AIP conformance without evidence.
8. SDK convenience must not become a second, looser protocol contract.

## Local verification / 本地验证

Run the three gates independently:

```bash
python scripts/run_core_gate.py
python scripts/run_enterprise_interop_gate.py
bash scripts/run_integration_gate.sh
python scripts/check_release_consistency.py
```

Current v0.4.3-alpha baseline: **85 Core + 51 Enterprise Interop + 34 Integration = 170 tests**.

For package-surface changes also run:

```bash
rm -rf dist build *.egg-info
python -m pip wheel . --no-build-isolation --no-deps -w dist
python scripts/verify_wheel.py
```

## Protocol/profile proposal checklist / 规范提案检查

A strong proposal explains:

- the real scenario that cannot currently be expressed safely;
- which layer owns the change;
- known/unknown external facts;
- identity/authorization implications;
- retry/reconcile/compensation implications;
- backward compatibility;
- positive and negative tests;
- claim-status change, if any.

## Pull request scope / PR 范围

Prefer focused PRs. Large refactors that mix normative changes, dependency upgrades and unrelated formatting are harder to review safely. Maintainers may ask to split them.

## Security issues / 安全问题

Follow `SECURITY.md`. Never put credentials, private enterprise data, real exploit details or sensitive logs into a public issue/fixture/report.

## Licensing / 贡献许可

Project-original material is Apache-2.0. By intentionally submitting a contribution, you agree that it may be accepted under Apache-2.0 as described by Section 5 of the license, unless an explicit permitted exception is stated. You must have the right to submit the material.

## Governance / 治理

See `GOVERNANCE.md` for roles, normative-change review and maintainer decision boundaries. Acceptance of a contribution does not automatically expand normative/conformance/certification status.

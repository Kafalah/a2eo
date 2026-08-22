# Quick Start / 快速开始

This guide is for a new developer who wants to understand and run A2EO without first reading the entire protocol corpus. / 本指南面向第一次接触 A2EO 的开发者，目标是在不先读完整规范的情况下快速跑通并理解边界。

## 1. Requirements / 环境

- Python 3.11+
- Git (for source install)
- Linux/macOS/Windows for the basic CLI demo
- Bash is required only for the repository Integration Gate script.

## 2. Run the first scenario / 先跑第一个场景

```bash
git clone https://github.com/Kafalah/a2eo.git
cd a2eo
python -m venv .venv
```

Activate the environment:

```bash
# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the local package and run the happy-path reference scenario:

```bash
python -m pip install -e .
a2eo happy
```

If you are in an offline/air-gapped environment and the required build tooling is already installed, avoid build-isolation dependency downloads:

```bash
python -m pip install -e . --no-build-isolation --no-deps
```

This offline form validates the project against the local toolchain; it does not install missing runtime dependencies.

The command prints JSON containing a deterministic scenario result plus audit evidence. This proves the installable Python surface works; it does **not** prove a real ERP/vendor integration.

Run all built-in reference scenarios:

```bash
a2eo all
```

Useful CLI checks:

```bash
a2eo --help
a2eo --version
```

After the package is actually published to PyPI, a clean environment can instead use:

```bash
python -m pip install --pre a2eo
a2eo happy
```

## 2.1 What success looks like / 成功运行应该看到什么

`a2eo happy` returns JSON with two top-level fields: `result` and `audit`. The exact generated identifiers may differ, but the scenario should close deterministically without a traceback. `a2eo --version` should report `a2eo 0.4.5a0`.

Common first-run problems:

- `a2eo: command not found` -> confirm the virtual environment is active and reinstall with `python -m pip install -e .`;
- dependency import error -> install runtime dependencies normally rather than using the offline `--no-deps` form;
- Integration Gate unavailable on Windows -> the repository shell wrapper requires Bash; Core/Enterprise Python gates remain directly runnable;
- a local demo passing does not mean a vendor Connector is safe for real mutation.

## 3. Understand the one idea that matters first / 先理解一个核心思想

A transport failure does not determine external business truth:

```text
Agent -> ERP mutation -> ERP commits -> response lost
```

A2EO records a stable Effect and treats the ambiguous state as unknown:

```text
Stable Effect Key -> RESERVE -> INVOKE -> CONFIRM
                                  |
                                  +-> ambiguity -> lookup/reconcile/manual
```

`RESERVED` therefore means **external outcome unknown**.

Do not implement:

```text
local != COMPLETED -> call ERP again
```

Recovery depends on the concrete operation's Connector Contract.

## 4. Understand compensation / 理解补偿

Cancellation/compensation is not a local rollback. It is another external mutation:

```text
Source Effect COMPLETED
  -> Compensation Effect Key
  -> RESERVE
  -> INVOKE
  -> CONFIRM / lookup / manual resolution
```

A timeout after cancellation may mean the cancellation succeeded. Forward-operation idempotency does not imply compensation idempotency.

Read next: `docs/manuals/12-compensation-manual-resolution-v0.4.2-zh-en.md`.

## 5. Run the verified release gates / 运行正式 Gate

Install repository development requirements:

```bash
python -m pip install -r requirements-dev.txt
```

Run independently:

```bash
python scripts/run_core_gate.py                 # 85
python scripts/run_enterprise_interop_gate.py   # 51
bash scripts/run_integration_gate.sh             # 34
python scripts/check_release_consistency.py
```

Expected v0.4.5-alpha total: **209 tests**.

The gates remain separate on purpose. A green Integration process does not prove that Core or Enterprise Interop ran.

## 6. Find the code you need / 找到需要的代码

```text
spec/ + schemas/ + conformance/   protocol/profile and invariants
bindings/                         AIP / A2A / MCP mappings
connectors/                       Connector SPI + basic Python SDK
reliability/                      Effect/reconcile/compensation/manual logic
external_sandbox/                 failure-injection HTTP/SQLite sandbox
src/a2eo/                      installable package entry surface
tests/                            regression/conformance suites
```

See `PROJECT_STRUCTURE.md` for normative-vs-reference boundaries.

## 7. Write or review a Connector / 开发 Connector

Start with:

- `docs/manuals/04-connector-development-guide-zh-en.md`
- `docs/manuals/11-enterprise-safety-connector-contract-v0.4.1-zh-en.md`
- `conformance/enterprise-safety-invariants-v0.4.1-alpha.md`

Before declaring retry safety, answer per operation:

- Is there a stable idempotency key?
- Can external truth be looked up by stable key/reference?
- Is NOT_FOUND strongly authoritative or eventually consistent?
- Does compensation have **its own** idempotency/lookup guarantees?
- What evidence can be retained?

## 8. Contribute / 参与贡献

Read:

- `CONTRIBUTING.md`
- `GOVERNANCE.md`
- `CODE_OF_CONDUCT.md`
- `SECURITY.md`

Use public issues for ordinary bugs/proposals and private reporting for vulnerabilities.

## 9. What not to infer / 不要误解

A successful local demo/gate does not establish:

- SAP/用友/金蝶 or other vendor compatibility;
- production IAM/HA/security certification;
- full AIP wire conformance/certification;
- safety for unattended real purchasing/payment/industrial control.

Those claims remain explicitly outside the verified v0.4.5-alpha boundary.

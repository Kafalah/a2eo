# A2EO Introduction & Quick Understanding Guide (English)

**Release: v0.4.3-alpha / Python distribution: 0.4.3a0**  
**Project: A2EO — Agent-to-Enterprise Operations**  
**Positioning: trusted execution and interoperability between agents and enterprise operations.**

## 1. What problem does A2EO solve?

A2EO is not mainly about whether an LLM can call an API. It focuses on the harder enterprise question: **when an Agent is about to change real business state in ERP, MES, WMS, TMS or another enterprise system, how can that operation be authorized, deterministic where possible, recoverable when uncertain, and auditable afterward?**

The dangerous case is often not a clean error. It looks like this:

```text
Agent requests purchase-order creation
        |
        v
ERP commits the purchase order
        |
        v
network timeout / response loss / worker crash
        |
        v
local runtime did not receive confirmation
        |
        v
Did the business effect happen?
```

Blind retry may create a duplicate. Marking the operation as failed may contradict the remote system. A2EO therefore models **unknown external truth** explicitly instead of asking the Agent or generic retry middleware to guess.

## 2. The core model in one view

```text
Natural Language
  -> Structured Intent
  -> Schema + Semantic Validation
  -> Trusted Identity / Delegation
  -> Authorization / Policy
  -> Human Approval if required
  -> Stable Effect
  -> Deterministic Connector Execution
  -> Evidence
  -> Reconciliation / Compensation / Exceptional Human Resolution
```

Two rules are central:

1. **Agent capability != authorization.** Being able to invoke a capability is not enterprise authority to execute it.
2. **`RESERVED` means external outcome unknown.** Lack of confirmation is not proof that nothing happened.

## 3. Relationship to AIP / A2A / MCP

A2EO does **not** replace AIP, A2A or MCP.

```text
MCP       A2A       AIP       future bindings
 |         |         |              |
 +---------+---------+--------------+
                   |
                   v
                 A2EO
 enterprise-operation semantics / trust / effects / recovery / evidence
                   |
                   v
           Connector SPI / SDK
                   |
        ERP / MES / WMS / TMS / ...
```

AIP/A2A/MCP can provide interaction or binding surfaces. A2EO focuses on the enterprise-operation semantics that must surround a real mutation. Connectors map those semantics into concrete enterprise systems.

The long-term layering rule is: **Core defines WHAT. Binding / Connector defines HOW.**

## 4. Why the project may be valuable

Enterprise Agent adoption is not only a connectivity problem. Real deployments encounter authorization boundaries, duplicate prevention, timeout-after-commit, eventual consistency, asymmetric cancellation guarantees, human exception handling and evidence requirements.

A2EO currently turns those concerns into reusable engineering objects and regression-tested invariants:

- stable Effect identity;
- RESERVE -> INVOKE -> CONFIRM;
- reconciliation after timeout or response loss;
- operation-level Connector capability contracts;
- Compensation-as-an-Effect;
- durable exceptional human resolution;
- trusted delegation / policy / approval;
- evidence and audit linkage;
- independent gates and negative tests.

That gives the project a path beyond a logistics demo: the Industrial & Logistics profile is the first validation domain, while future manufacturing, maintenance, procurement, warehouse, transport or other enterprise-operation profiles should only be added when real PoC or authoritative evidence justifies them.

## 5. Run it in about 10 minutes

Requirement: Python 3.11+.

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

Install and run:

```bash
python -m pip install -e .
a2eo happy
```

The command should print JSON containing `result` and `audit`. This proves the installable Python reference surface is working; it does **not** prove compatibility with a real vendor system.

Then try:

```bash
a2eo all
a2eo --version
```

For offline-install notes, expected behavior and troubleshooting, read `docs/manuals/01-quickstart-zh-en.md`.

## 6. How to read the codebase

A useful order for a first technical review is:

1. `README.md` / this guide — understand the claim boundary;
2. `docs/architecture.md` — understand the layers;
3. `reliability/effects.py` — understand stable Effects;
4. `connectors/capabilities.py` + `connectors/spi.py` — understand operation contracts;
5. `reliability/connector_runtime.py` — understand live execution and compensation;
6. `reliability/manual_control.py` — understand exceptional human resolution;
7. `bindings/` — see how AIP/A2A/MCP map into the core;
8. `conformance/` + `tests/` — see how safety claims are enforced.

## 7. Current verified scope

v0.4.3-alpha retains three independent gates:

- Core: 85
- Enterprise Interop: 51
- Integration: 34
- Total: 170

This release is primarily a **publication-closure and documentation-UX release**. It does not invent new Core states or broaden protocol/vendor claims. The v0.4.1 per-operation Connector Contract and v0.4.2 Compensation/Manual Resolution semantics remain current versioned safety baselines.

## 8. What this release does not claim

Do not present v0.4.3-alpha as:

- Production Ready, Stable or Certified;
- full AIP/A2A/MCP conformance or certification;
- SAP, Yonyou, Kingdee or other vendor compatibility;
- Production IAM / HA / immutable enterprise audit;
- enterprise security certification;
- safe unattended execution for real purchasing, payment or industrial safety control.

Those claims require new evidence; they are not implied by the local test suite.

## 9. Read next

- Quickstart: `docs/manuals/01-quickstart-zh-en.md`
- Architecture: `docs/architecture.md`
- Connector development: `docs/manuals/04-connector-development-guide-zh-en.md`
- Reconciliation: `docs/manuals/05-reconciliation-saga-guide-zh-en.md`
- Compensation/manual resolution: `docs/manuals/12-compensation-manual-resolution-v0.4.2-zh-en.md`
- Conformance: `docs/manuals/07-conformance-testing-guide-zh-en.md`
- Enterprise PoC: `docs/manuals/08-hosting-poc-guide-zh-en.md`
- Full documentation router: `HANDBOOK.md`

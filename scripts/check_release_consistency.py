# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "conformance/manifest-v0.4.5-alpha.json"


def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit(f"RELEASE CONSISTENCY FAIL: {message}")


def contains(rel: str, *needles: str) -> None:
    p = ROOT / rel
    require(p.is_file(), f"missing {rel}")
    text = p.read_text(encoding="utf-8")
    for needle in needles:
        require(needle in text, f"{rel} missing {needle!r}")


def main() -> int:
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    g = m["gates"]
    require(m["release_version"] == "0.4.5-alpha", "release version drift")
    require(m["implementation_version"] == "0.4.5a0", "implementation version drift")
    require(m["domain_profile_version"] == "0.2.0-alpha", "profile version drift")
    require(m["license"] == "Apache-2.0", "license drift")
    require((g["core"]["tests"], g["enterprise_interop"]["tests"], g["integration"]["tests"], g["total"]) == (88,87,34,209), "gate count drift")
    require(88 + 87 + 34 == g["total"], "gate total drift")

    with (ROOT / "pyproject.toml").open("rb") as fh:
        project = tomllib.load(fh)["project"]
    require(project["version"] == "0.4.5a0", "pyproject version drift")
    contains("src/a2eo/__init__.py", '__version__ = "0.4.5a0"')
    contains("hosted/app.py", 'version="0.4.5a0"', 'X-A2EO-Version')
    contains("hosted/__init__.py", '__version__ = "0.4.5a0"')
    contains("bindings/mcp/adapter.py", 'SERVER_VERSION = "0.4.5a0"')
    contains("bindings/a2a/adapter.py", "'version':'0.4.5a0'")
    contains("distributed/common.py", 'IMPLEMENTATION_VERSION = "0.4.5a0"', 'DEMO_ENVELOPE_VERSION = "0.4.5-alpha"')

    contains("README.md", "v0.4.5-alpha", "a2eo doctor", "a2eo cn-quickstart", "AIPEnterpriseAuthorityContext", "Capability ≠ Authority")
    contains("README.en.md", "v0.4.5-alpha", "AIP Trust Context v2", "cn-quickstart")
    contains("HANDBOOK.md", "中文文档是项目默认学习路径", "docs/zh-CN/13-贡献指南.md")
    contains("CONTRIBUTING.md", "中文新人体验", "python scripts/run_release_gate.py")

    for name in [
        "README.md", "00-项目总览.md", "01-快速开始.md", "02-核心概念.md", "03-Effect生命周期.md",
        "04-安全身份与委托.md", "05-Connector开发.md", "06-AIP集成.md", "07-MCP集成.md", "08-A2A集成.md",
        "09-对账补偿与人工处置.md", "10-一致性与测试.md", "11-ERPNext真实Demo.md", "12-部署与PoC.md", "13-贡献指南.md",
    ]:
        require((ROOT / "docs/zh-CN" / name).is_file(), f"Chinese documentation missing: {name}")

    contains("bindings/aip/trust.py", "AIPEnterpriseAuthorityContext", "bind_aip_enterprise_authority", "capability_is_authority", "a2eo-cai", "not-acps-standard")
    contains("governance/operation.py", "class CanonicalOperation", "TASK_TENANT_MISMATCH", "amount must be finite", "payload.amount does not match")
    contains("bindings/aip/trust-mapping-v0.4.5-alpha.json", '"acps_release": "2.1.0"', '"aip_interaction_spec": "ACPs-spec-AIP-v02.01"')
    contains("conformance/aip-trust-context-invariants-v0.4.5-alpha.md", "Canonical Operation / tenant boundary", "execution_context=None")
    contains("reliability/delegated_execution.py", "create_purchase_order_with_aip_trust", "aip.trust_context.bound", "execution_context=evidence")
    contains("hosted/store.py", "execution_context_json", "execution_context_hash", "different execution context", "refusing execution_context downgrade on replay")
    contains("schemas/effect-record.schema.json", "execution_context", "execution_context_hash")
    contains("src/a2eo/cn_quickstart.py", "A2EO 中文 10 分钟快速验证", "run_doctor", "run_cn_quickstart")

    contains("scripts/run_core_gate.py", "tests.test_cn_quickstart_v045", "expected_total=88")
    contains("scripts/run_enterprise_interop_gate.py", "tests.test_aip_trust_context_v045", "tests.test_release_consistency_v045", "expected_total=87")
    contains("scripts/run_integration_gate.py", "expected_total=34")
    contains("scripts/run_release_gate.py", "209", "run_core_gate.py", "run_enterprise_interop_gate.py", "run_integration_gate.py")
    contains("scripts/gate_runner.py", 'SRC = ROOT / "src"', 'sys.path.insert(0, candidate)', 'PYTHONPATH')
    contains(".github/workflows/ci.yml", "python -m pip install -e .", "Clean-checkout package import", "import a2eo")

    for schema in (ROOT / "schemas").glob("*.schema.json"):
        data = json.loads(schema.read_text())
        sid = data.get("$id")
        if sid is not None:
            require(isinstance(sid, str) and sid.startswith("urn:a2eo:schema:"), f"schema id drift: {schema.name}")

    print("RELEASE CONSISTENCY PASS: v0.4.5-alpha / 0.4.5a0; 209 tests; Chinese primary docs; AIP Trust Context v2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

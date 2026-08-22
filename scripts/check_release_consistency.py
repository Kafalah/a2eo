# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "conformance" / "manifest-v0.4.4-alpha.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"RELEASE CONSISTENCY FAIL: {message}")


def require_contains(rel: str, needles: list[str]) -> None:
    path = ROOT / rel
    require(path.is_file(), f"missing required file: {rel}")
    text = path.read_text(encoding="utf-8")
    for needle in needles:
        require(needle in text, f"{rel} missing {needle!r}")


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    gates = manifest["gates"]
    require(manifest["release_version"] == "0.4.4-alpha", "release_version drift")
    require(manifest["implementation_version"] == "0.4.4a0", "implementation_version drift")
    require(manifest["domain_profile_version"] == "0.2.0-alpha", "profile version drift")
    require(manifest["license"] == "Apache-2.0", "license drift")
    require(manifest["copyright"] == "Copyright 2026 Kafalah", "copyright drift")
    require(gates["core"]["tests"] == 85, "Core count drift")
    require(gates["enterprise_interop"]["tests"] == 72, "Enterprise Interop count drift")
    require(gates["integration"]["tests"] == 34, "Integration count drift")
    require(gates["total"] == 191, "total count drift")
    require(85 + 72 + 34 == gates["total"], "component total drift")

    for rel in ["README.md", "README.en.md", "RELEASE_NOTES_v0.4.4-alpha.md", "RELEASE_CHECKLIST.md", "HANDBOOK.md"]:
        require_contains(rel, ["191 tests"] if rel not in {"RELEASE_CHECKLIST.md"} else ["191 tests", "72 Enterprise Interop"])

    require_contains("README.md", [
        "中国开发者优先版本", "China-first", "AIPTrustContext", "ACPs v2.1.0",
        "ERPNextPurchaseOrderConnector", "RESERVED", "72 Enterprise Interop", "34 Integration",
        "docs/zh-CN/aip-integration.md", "README.en.md",
    ])
    require_contains("README.en.md", [
        "China-first", "AIPTrustContext", "ERPNextPurchaseOrderConnector", "191 tests",
    ])
    require_contains("POSITIONING.md", [
        "A2EO does not replace AIP, A2A, MCP or future Agent interaction protocols.",
        "Core defines WHAT. Binding / Connector defines HOW.",
        "ACPs ecosystem mapping is pinned to release `2.1.0`",
    ])

    # Packaging identity.
    with (ROOT / "pyproject.toml").open("rb") as fh:
        project = tomllib.load(fh)["project"]
    require(project["name"] == "a2eo", "pyproject name drift")
    require(project["version"] == "0.4.4a0", "pyproject version drift")
    require(project["license"] == "Apache-2.0", "pyproject license drift")
    require(project.get("scripts", {}).get("a2eo") == "a2eo.cli:main", "CLI entry point drift")
    require(any(a.get("name") == "Kafalah" for a in project.get("authors", [])), "author drift")
    package_init = (ROOT / "src/a2eo/__init__.py").read_text()
    require('__version__ = "0.4.4a0"' in package_init, "package __version__ drift")

    # Runtime implementation identity remains distinct from profile compatibility.
    require_contains("hosted/app.py", [
        'version="0.4.4a0"', 'X-A2EO-Version', '"profile_version":"0.2.0-alpha"',
    ])
    require_contains("hosted/__init__.py", ['__version__ = "0.4.4a0"'])
    require_contains("bindings/mcp/adapter.py", ['SERVER_VERSION = "0.4.4a0"'])
    require_contains("bindings/a2a/adapter.py", ["'version':'0.4.4a0'", "'a2eoProfileVersion': '0.2.0-alpha'"])
    require_contains("distributed/common.py", [
        'IMPLEMENTATION_VERSION = "0.4.4a0"', 'DEMO_ENVELOPE_VERSION = "0.4.4-alpha"',
    ])

    # AIP v0.4.4 trust binding: ecosystem release != interaction wire version.
    require_contains("bindings/aip/trust.py", [
        'acps_release: str = "2.1.0"', 'protocol_version: str = "02.01"',
        "if aic != sender", "TRUSTED_ACS_SOURCES", "skill_ids_advisory",
    ])
    require_contains("bindings/aip/trust-mapping-v0.4.4-alpha.json", [
        '"acps_release": "2.1.0"', '"aip_interaction_spec": "ACPs-spec-AIP-v02.01"',
        "ACS skills remain advisory",
    ])
    require_contains("bindings/aip/exact-wire-mapping-v0.4.0-alpha.json", [
        "ACPs-spec-AIP-v02.01", "direct_rpc_url",
    ])
    require_contains("conformance/aip-trust-context-invariants-v0.4.4-alpha.md", [
        "senderId", "Registry / Discovery", "enterprise authority", "2.1.0", "02.01",
    ])

    # Real ERPNext connector safety boundary.
    require_contains("connectors/erpnext.py", [
        "ERPNextPurchaseOrderConnector", "custom_a2eo_effect_key", "effect_key_unique",
        "not_found_proves_no_effect=False", "multiple_purchase_orders_for_effect_key",
        "Purchase%20Order",
    ])
    require_contains("docs/zh-CN/erpnext-demo.md", [
        "Unique", "response lost", "RESERVED", "CONFIRMED", "而不是盲目创建第二张单",
    ])
    require_contains("examples/aip_erpnext_response_loss_demo.py", [
        "LoseFirstConfirmation", "SIMULATED_RESPONSE_LOSS_AFTER_ERPNEXT_COMMIT", "reconcile_connector_effect",
    ])

    # Gate wiring.
    require_contains("scripts/run_enterprise_interop_gate.py", [
        "tests.test_aip_trust_context_v044", "tests.test_erpnext_connector_v044",
        "tests.test_release_consistency_v044", "expected_total=72",
    ])
    require_contains("scripts/run_core_gate.py", ["expected_total=85"])
    require_contains("scripts/run_integration_gate.py", ["expected_total=34"])
    require_contains("scripts/run_release_gate.sh", [
        "Core (85)", "Enterprise Interop (72)", "Integration (34)", "191 tests (85 + 72 + 34)",
    ])
    require_contains(".github/workflows/ci.yml", [
        gates["core"]["command"], gates["enterprise_interop"]["command"], gates["integration"]["command"],
        "python -m build --no-isolation", "python scripts/verify_wheel.py", "python scripts/verify_sdist.py",
        "python scripts/audit_publication_tree.py",
    ])

    # Current public docs should not carry the previous implementation/count as current metadata.
    current_docs = [
        "README.md", "README.en.md", "HANDBOOK.md", "POSITIONING.md", "PROJECT_STRUCTURE.md",
        "RELEASE_CHECKLIST.md", "RELEASE_NOTES_v0.4.4-alpha.md", "ROADMAP.md",
        "docs/introduction.zh-CN.md", "docs/introduction.en.md", "docs/manuals/README.md",
        "docs/manuals/01-quickstart-zh-en.md", "docs/manuals/07-conformance-testing-guide-zh-en.md",
    ]
    for rel in current_docs:
        text = (ROOT / rel).read_text()
        require("0.4.3a0" not in text, f"stale current implementation version in {rel}")

    require_contains("docs/introduction.zh-CN.md", ["0.4.4a0", "Enterprise Interop：72", "Total：191"])
    require_contains("docs/introduction.en.md", ["0.4.4a0", "Enterprise Interop: 72", "Total: 191"])
    require_contains("docs/manuals/01-quickstart-zh-en.md", ["a2eo 0.4.4a0", "191 tests", "RESERVED"])
    require_contains("docs/manuals/07-conformance-testing-guide-zh-en.md", ["191 tests", "manifest-v0.4.4-alpha.json"])

    # Open-source publication contract.
    require_contains("LICENSE", ["Apache License", "Version 2.0"])
    require_contains("NOTICE", ["Copyright 2026 Kafalah", "Apache License, Version 2.0"])
    require_contains("COPYRIGHT", ["Copyright 2026 Kafalah", "SPDX-License-Identifier: Apache-2.0"])
    require_contains("MANIFEST.in", ["README.en.md", "RELEASE_NOTES_v0.4.4-alpha.md", "recursive-include examples *.sh *.py"])

    # Schema identity must not claim an unowned canonical HTTPS domain.
    for schema in (ROOT / "schemas").glob("*.schema.json"):
        data = json.loads(schema.read_text())
        sid = data.get("$id")
        if sid is not None:
            require(isinstance(sid, str) and sid.startswith("urn:a2eo:schema:"), f"schema $id drift: {schema.name}")

    # Project-owned source/config files retain SPDX headers.
    source_roots = [
        "connectors", "reliability", "governance", "hosted", "bindings", "src",
        "external_sandbox", "distributed", "scripts", "tests", "schemas", ".github/workflows", "examples",
    ]
    for root_name in source_roots:
        root = ROOT / root_name
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix not in {".py", ".sh", ".yml", ".yaml"}:
                continue
            head = path.read_text(errors="replace")[:400]
            require("Copyright 2026 Kafalah" in head and "SPDX-License-Identifier: Apache-2.0" in head,
                    f"source license header drift: {path.relative_to(ROOT)}")

    # Legacy project identity must not reappear.
    legacy_identities = ["AIP" + "-LIP", "aip" + "-lip", "aip" + "_lip", "AIP" + "_LIP", "aip" + "Lip"]
    text_suffixes = {".py", ".md", ".txt", ".json", ".toml", ".yml", ".yaml", ".sh", ".example"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in text_suffixes or "__pycache__" in path.parts:
            continue
        body = path.read_text(errors="replace")
        require(not any(token in body for token in legacy_identities), f"legacy project identity remains: {path.relative_to(ROOT)}")

    print("RELEASE CONSISTENCY PASS: 191 tests; AIP v2.1 trust context; ERPNext reference; Apache-2.0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

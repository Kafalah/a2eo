# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "conformance" / "manifest-v0.4.3-alpha.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def require_contains(path: str, needles: list[str]) -> None:
    text = (ROOT / path).read_text()
    missing = [needle for needle in needles if needle not in text]
    require(not missing, f"{path} release metadata drift: missing {missing}")


def main() -> int:
    manifest = json.loads(MANIFEST.read_text())
    gates = manifest["gates"]
    expected = (
        gates["core"]["tests"]
        + gates["enterprise_interop"]["tests"]
        + gates["integration"]["tests"]
    )
    require(expected == gates["total"], f"manifest total drift: components={expected}, total={gates['total']}")
    require(manifest.get("license") == "Apache-2.0", "manifest license must be Apache-2.0")
    require(manifest.get("copyright") == "Copyright 2026 Kafalah", "manifest copyright drift")

    count_needles = [
        f"{gates['core']['tests']} Core",
        f"{gates['enterprise_interop']['tests']} Enterprise Interop",
        f"{gates['integration']['tests']} Integration",
        f"{gates['total']} tests",
    ]
    for rel in ["README.md", "RELEASE_NOTES_v0.4.3-alpha.md", "RELEASE_CHECKLIST.md"]:
        require_contains(rel, count_needles)

    # Three gates must remain independently invokable in CI and in the release driver.
    gate_commands = [
        gates["core"]["command"],
        gates["enterprise_interop"]["command"],
        gates["integration"]["command"],
    ]
    require_contains(".github/workflows/ci.yml", gate_commands)
    require_contains("scripts/run_release_gate.sh", gate_commands + ["python scripts/check_release_consistency.py"])

    # The actual gate scripts must carry the same expected totals as the manifest.
    gate_scripts = {
        "scripts/run_core_gate.py": gates["core"]["tests"],
        "scripts/run_enterprise_interop_gate.py": gates["enterprise_interop"]["tests"],
        "scripts/run_integration_gate.py": gates["integration"]["tests"],
    }
    for rel, count in gate_scripts.items():
        text = (ROOT / rel).read_text()
        require(
            re.search(rf"expected_total\s*=\s*{count}\b", text) is not None,
            f"{rel} expected_total drift: expected {count}",
        )

    # Open-source publication contract.
    license_text = (ROOT / "LICENSE").read_text()
    require("Apache License" in license_text and "Version 2.0" in license_text, "LICENSE is not Apache-2.0 text")
    require_contains("NOTICE", ["Copyright 2026 Kafalah", "Apache License, Version 2.0"])
    require_contains("COPYRIGHT", ["Copyright 2026 Kafalah", "SPDX-License-Identifier: Apache-2.0"])
    require_contains("docs/licensing-zh-en.md", ["Apache License 2.0", "Copyright 2026 Kafalah"])
    require(not (ROOT / "docs/license-options.md").exists(), "obsolete non-license license-options.md must not ship")
    require_contains("PROJECT_STRUCTURE.md", ["v0.4.3-alpha", "Apache-2.0", "not immutable"])

    with (ROOT / "pyproject.toml").open("rb") as fh:
        project = tomllib.load(fh)["project"]
    require(project["name"] == "a2eo", "pyproject project name drift")
    require(project["version"] == "0.4.3a0", "pyproject version drift")
    require(project["license"] == "Apache-2.0", "pyproject license expression drift")
    require(project.get("license-files") == ["LICENSE", "NOTICE", "COPYRIGHT"], "pyproject license-files drift")
    require(any(author.get("name") == "Kafalah" for author in project.get("authors", [])), "pyproject author/copyright owner drift")
    require(project.get("scripts", {}).get("a2eo") == "a2eo.cli:main", "pyproject console script drift")
    urls = project.get("urls", {})
    for key in ["Homepage", "Repository", "Documentation", "Issues", "Changelog"]:
        require(key in urls and urls[key].startswith("https://github.com/Kafalah/a2eo"), f"pyproject URL drift: {key}")

    package_init = (ROOT / "src" / "a2eo" / "__init__.py").read_text()
    require(f'__version__ = "{project["version"]}"' in package_init, "package __version__ drift")
    setuptools_cfg = tomllib.loads((ROOT / "pyproject.toml").read_text()).get("tool", {}).get("setuptools", {})
    require("a2eo.schemas" in setuptools_cfg.get("packages", []), "packaged schema module missing from setuptools packages")
    require(setuptools_cfg.get("package-data", {}).get("a2eo.schemas") == ["*.json"], "schema package-data drift")

    # A2EO implementation identity and profile compatibility version are distinct.
    require_contains("hosted/app.py", [
        'version="0.4.3a0"', 'X-A2EO-Version', '"profile_version":"0.2.0-alpha"',
        '"service":"a2eo-core-reliability-binding-alpha"',
    ])
    require_contains("bindings/mcp/adapter.py", [
        'SERVER_NAME = "a2eo-mcp-binding"', 'SERVER_VERSION = "0.4.3a0"',
    ])
    require_contains("bindings/a2a/adapter.py", [
        "urn:a2eo:profile:industrial-logistics:v0.2",
        "'a2eoProfileVersion': '0.2.0-alpha'",
        "'version':'0.4.3a0'",
    ])
    require_contains("hosted/__init__.py", ['__version__ = "0.4.3a0"'])
    require_contains("distributed/common.py", [
        'IMPLEMENTATION_VERSION = "0.4.3a0"',
        'DEMO_ENVELOPE_VERSION = "0.4.3-alpha"',
    ])
    for rel in [
        "distributed/supplier_agent.py",
        "distributed/logistics_agent.py",
        "distributed/policy_service.py",
        "distributed/factory_coordinator.py",
    ]:
        body = (ROOT / rel).read_text()
        require("0.0.4-preview" not in body and '"0.0.3"' not in body, f"distributed public version drift: {rel}")
    require_contains("POSITIONING.md", [
        "A2EO — Agent-to-Enterprise Operations",
        "A2EO does not replace AIP, A2A, MCP or future Agent interaction protocols.",
        "Core defines WHAT. Binding / Connector defines HOW.",
    ])
    require_contains("docs/manuals/README.md", ["A2EO v0.4.3-alpha Manuals"])

    # Schema identity must not claim an unowned canonical HTTPS domain.
    for schema in (ROOT / "schemas").glob("*.schema.json"):
        data = json.loads(schema.read_text())
        sid = data.get("$id")
        if sid is not None:
            require(isinstance(sid, str) and sid.startswith("urn:a2eo:schema:"), f"schema $id drift: {schema.name}: {sid}")

    # Pre-publication rename must be complete for project-owned identity spellings; AIP itself remains a Binding.
    legacy_identities = ["AIP" + "-LIP", "aip" + "-lip", "aip" + "_lip", "AIP" + "_LIP", "aip" + "Lip"]
    text_suffixes = {".py", ".md", ".txt", ".json", ".toml", ".yml", ".yaml", ".sh", ".example"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in text_suffixes:
            continue
        body = path.read_text(errors="replace")
        require(not any(token in body for token in legacy_identities), f"legacy project identity remains: {path.relative_to(ROOT)}")

    # Public community/release surface must ship with the source release.
    required_public_files = [
        "ROADMAP.md", "CODE_OF_CONDUCT.md", "SUPPORT.md",
        ".github/CODEOWNERS", ".github/pull_request_template.md", ".github/dependabot.yml",
        ".github/ISSUE_TEMPLATE/bug.yml", ".github/ISSUE_TEMPLATE/protocol-proposal.yml",
        ".github/ISSUE_TEMPLATE/enterprise-reality.yml", ".github/ISSUE_TEMPLATE/documentation.yml",
        ".github/ISSUE_TEMPLATE/config.yml", ".github/workflows/publish-pypi.yml",
        "docs/public-release-guide-zh-en.md",
        "docs/introduction.zh-CN.md", "docs/introduction.en.md",
        "MANIFEST.in", "scripts/verify_sdist.py", "scripts/audit_publication_tree.py",
    ]
    for rel in required_public_files:
        require((ROOT / rel).is_file(), f"public release surface missing: {rel}")
    require_contains("README.md", ["30-second overview", "5-minute quickstart", "a2eo happy", "170 tests", "docs/introduction.zh-CN.md", "docs/introduction.en.md"])
    require_contains("HANDBOOK.md", ["10-minute", "Connector", "Release / reviewer path"])
    require_contains("docs/introduction.zh-CN.md", ["A2EO", "AIP / A2A / MCP", "0.4.3a0", "170"])
    require_contains("docs/introduction.en.md", ["A2EO", "AIP / A2A / MCP", "0.4.3a0", "170"])
    require_contains("docs/manuals/01-quickstart-zh-en.md", ["a2eo happy", "170 tests", "RESERVED"])
    publish = (ROOT / ".github" / "workflows" / "publish-pypi.yml").read_text()
    require("id-token: write" in publish and "pypa/gh-action-pypi-publish@release/v1" in publish, "PyPI Trusted Publishing workflow drift")
    require("PYPI_TOKEN" not in publish and "password:" not in publish, "long-lived PyPI credential must not be configured")

    # New safety suites must stay wired into their correct independent gates.
    require_contains("scripts/run_enterprise_interop_gate.py", ["tests.test_compensation_effect_v042"])
    require_contains("scripts/run_integration_gate.py", ["tests.test_external_compensation_v042"])
    require_contains(".github/workflows/ci.yml", [
        "python -m build --no-isolation",
        "python scripts/verify_wheel.py",
        "python scripts/verify_sdist.py",
        "python scripts/audit_publication_tree.py",
    ])
    require_contains(".github/workflows/publish-pypi.yml", [
        "python -m build --no-isolation",
        "python scripts/verify_wheel.py",
        "python scripts/verify_sdist.py",
        "python scripts/audit_publication_tree.py",
        "actions/upload-artifact@v7",
        "actions/download-artifact@v8",
    ])

    # Project-owned executable source/config files should retain machine-readable licensing headers.
    source_roots = [
        "connectors", "reliability", "governance", "hosted", "bindings", "src",
        "external_sandbox", "distributed", "scripts", "tests", "schemas", ".github/workflows",
    ]
    for root_name in source_roots:
        root = ROOT / root_name
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix not in {".py", ".sh", ".yml", ".yaml"}:
                continue
            head = path.read_text(errors="replace")[:400]
            require(
                "Copyright 2026 Kafalah" in head and "SPDX-License-Identifier: Apache-2.0" in head,
                f"source license header drift: {path.relative_to(ROOT)}",
            )

    print(f"RELEASE CONSISTENCY PASS: {gates['total']} tests; Apache-2.0; Copyright 2026 Kafalah")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

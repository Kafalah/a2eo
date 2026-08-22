# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReleaseConsistencyV045Tests(unittest.TestCase):
    def test_manifest_counts_and_version(self):
        m = json.loads((ROOT / "conformance/manifest-v0.4.5-alpha.json").read_text())
        self.assertEqual(m["release_version"], "0.4.5-alpha")
        self.assertEqual(m["implementation_version"], "0.4.5a0")
        self.assertEqual(m["gates"]["total"], 209)
        self.assertEqual(88 + 87 + 34, 209)

    def test_chinese_primary_documentation_path_is_complete(self):
        expected = [
            "README.md", "00-项目总览.md", "01-快速开始.md", "02-核心概念.md", "03-Effect生命周期.md",
            "04-安全身份与委托.md", "05-Connector开发.md", "06-AIP集成.md", "07-MCP集成.md", "08-A2A集成.md",
            "09-对账补偿与人工处置.md", "10-一致性与测试.md", "11-ERPNext真实Demo.md", "12-部署与PoC.md", "13-贡献指南.md",
        ]
        for name in expected:
            path = ROOT / "docs/zh-CN" / name
            self.assertTrue(path.is_file(), name)
            self.assertGreater(path.stat().st_size, 200, name)

    def test_release_consistency_script_passes(self):
        cp = subprocess.run([sys.executable, "scripts/check_release_consistency.py"], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
        self.assertIn("0.4.5", cp.stdout)
        self.assertIn("209", cp.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from a2eo.cn_quickstart import run_cn_quickstart, run_doctor

ROOT = Path(__file__).resolve().parents[1]


class ChineseQuickstartV045Tests(unittest.TestCase):
    def test_doctor_passes_in_test_environment(self):
        result = run_doctor()
        self.assertTrue(result["ok"])
        self.assertGreaterEqual(len(result["checks"]), 4)

    def test_cn_quickstart_runs_full_trust_authority_effect_chain(self):
        result = run_cn_quickstart()
        self.assertTrue(result["ok"])
        self.assertTrue(result["authorization"]["allowed"])
        self.assertEqual(result["effect_status"], "COMPLETED")
        self.assertTrue(result["event_chain_valid"])
        self.assertIn("aip.trust_context.bound", result["events"])
        self.assertIn("authorization.decision", result["events"])

    def test_cli_cn_quickstart_is_human_readable_chinese(self):
        cp = subprocess.run(
            [sys.executable, "-m", "a2eo.cli", "cn-quickstart"],
            cwd=ROOT,
            env={**__import__("os").environ, "PYTHONPATH": f"{ROOT / 'src'}:{ROOT}"},
            text=True,
            capture_output=True,
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)
        self.assertIn("中文 10 分钟快速验证", cp.stdout)
        self.assertIn("✅ 已跑通", cp.stdout)
        self.assertIn("AIP可信身份", cp.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)

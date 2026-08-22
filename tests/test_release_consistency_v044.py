# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReleaseConsistencyV044Tests(unittest.TestCase):
    def test_manifest_total_and_publication_metadata_are_consistent(self):
        manifest = json.loads((ROOT / "conformance/manifest-v0.4.4-alpha.json").read_text())
        gates = manifest["gates"]
        self.assertEqual(manifest["release_version"], "0.4.4-alpha")
        self.assertEqual(manifest["implementation_version"], "0.4.4a0")
        self.assertEqual(manifest["domain_profile_version"], "0.2.0-alpha")
        self.assertEqual(
            gates["total"],
            gates["core"]["tests"]
            + gates["enterprise_interop"]["tests"]
            + gates["integration"]["tests"],
        )
        cp = subprocess.run(
            [sys.executable, "scripts/check_release_consistency.py"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(cp.returncode, 0, cp.stdout + cp.stderr)

    def test_historical_release_metadata_remains_repaired(self):
        notes = (ROOT / "RELEASE_NOTES_v0.4.0-alpha.md").read_text()
        changelog = (ROOT / "CHANGELOG.md").read_text()
        self.assertNotIn("26 Enterprise Interop machine tests", notes)
        self.assertNotIn("Total verified baseline: 135 tests", notes)
        self.assertNotIn("26-test isolated gate", changelog)
        self.assertIn("27 Enterprise Interop machine tests", notes)
        self.assertIn("Total verified baseline: 136 tests", notes)


if __name__ == "__main__":
    unittest.main()

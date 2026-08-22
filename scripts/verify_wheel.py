# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
EXPECTED_VERSION = "0.4.5a0"
EXPECTED_NAME = "a2eo"


def main() -> int:
    wheels = sorted(DIST.glob(f"a2eo-{EXPECTED_VERSION}-*.whl"))
    if len(wheels) != 1:
        raise SystemExit(f"expected exactly one {EXPECTED_VERSION} wheel, got {[p.name for p in wheels]}")
    wheel = wheels[0]
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        metadata_names = [n for n in names if n.endswith(".dist-info/METADATA")]
        if len(metadata_names) != 1:
            raise SystemExit("wheel must contain exactly one METADATA file")
        metadata = archive.read(metadata_names[0]).decode("utf-8")
        for expected in [
            f"Name: {EXPECTED_NAME}",
            f"Version: {EXPECTED_VERSION}",
            "License-Expression: Apache-2.0",
            "Author: Kafalah",
            "Project-URL: Homepage, https://github.com/Kafalah/a2eo",
            "Project-URL: Repository, https://github.com/Kafalah/a2eo",
            "Project-URL: Issues, https://github.com/Kafalah/a2eo/issues",
        ]:
            if expected not in metadata:
                raise SystemExit(f"wheel metadata missing {expected!r}")
        entry_points = [n for n in names if n.endswith(".dist-info/entry_points.txt")]
        if len(entry_points) != 1:
            raise SystemExit("wheel must contain exactly one entry_points.txt")
        entry_text = archive.read(entry_points[0]).decode("utf-8")
        if "a2eo = a2eo.cli:main" not in entry_text:
            raise SystemExit("wheel missing a2eo console entry point")
        init_text = archive.read("a2eo/__init__.py").decode("utf-8")
        if f'__version__ = "{EXPECTED_VERSION}"' not in init_text:
            raise SystemExit("wheel package __version__ drift")

        for filename in ["LICENSE", "NOTICE", "COPYRIGHT"]:
            if not any(n.endswith(f"/licenses/{filename}") for n in names):
                raise SystemExit(f"wheel missing license artifact {filename}")
        if any("__pycache__" in n or n.endswith(".pyc") for n in names):
            raise SystemExit("wheel contains Python runtime cache artifacts")
        required_packages = ["a2eo/", "a2eo/schemas/", "connectors/", "reliability/", "governance/", "bindings/"]
        for prefix in required_packages:
            if not any(n.startswith(prefix) for n in names):
                raise SystemExit(f"wheel missing expected package prefix {prefix}")
        if "governance/operation.py" not in names:
            raise SystemExit("wheel missing governance/operation.py CanonicalOperation implementation")
        source_schema_count = len(list((ROOT / "schemas").glob("*.schema.json")))
        wheel_schema_count = len([n for n in names if n.startswith("a2eo/schemas/") and n.endswith(".schema.json")])
        if wheel_schema_count != source_schema_count:
            raise SystemExit(f"wheel schema payload drift: source={source_schema_count}, wheel={wheel_schema_count}")
    print(f"WHEEL VERIFY PASS: {wheel.name}; Apache-2.0; Copyright 2026 Kafalah")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

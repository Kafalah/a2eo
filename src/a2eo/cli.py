# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from . import __version__
from .scenarios import build_demo
from .cn_quickstart import render_cn_quickstart, render_doctor, run_cn_quickstart, run_doctor

SCENARIOS = [
    "happy",
    "human-approval",
    "human-reject",
    "supplier-reject",
    "no-asn",
    "partial",
    "deadline-fail",
    "unauthorized-a",
]


def serialize_result(result, audit):
    return {
        "result": asdict(result),
        "audit": audit.export(),
    }


def run_named(name: str):
    kwargs = {}
    run_kwargs = {}
    if name == "happy":
        pass
    elif name == "human-approval":
        kwargs["auto_limit"] = 500
    elif name == "human-reject":
        kwargs["auto_limit"] = 500
        run_kwargs["human_approval"] = "REJECT"
    elif name == "supplier-reject":
        kwargs["reject_a"] = True
    elif name == "no-asn":
        run_kwargs["include_asn"] = False
    elif name == "partial":
        run_kwargs["received_quantity"] = 1
    elif name == "deadline-fail":
        run_kwargs["deadline_hours"] = 4
    elif name == "unauthorized-a":
        kwargs["register_a"] = False
    else:
        raise ValueError(f"Unknown scenario: {name}")

    orch, ctx = build_demo(**kwargs)
    result = orch.run(**run_kwargs)
    return serialize_result(result, ctx["audit"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="a2eo",
        description="Run A2EO deterministic reference scenarios (experimental alpha).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "scenario",
        nargs="?",
        default="happy",
        choices=[*SCENARIOS, "all", "doctor", "cn-quickstart"],
        help="运行参考场景；中国开发者首次使用建议先运行 doctor，再运行 cn-quickstart",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.scenario == "doctor":
        print(render_doctor(run_doctor()))
        return 0
    if args.scenario == "cn-quickstart":
        result = run_cn_quickstart()
        print(render_cn_quickstart(result))
        return 0 if result["ok"] else 1
    if args.scenario == "all":
        data = {name: run_named(name)["result"] for name in SCENARIOS}
    else:
        data = run_named(args.scenario)
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "build", "dist", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".json", ".toml", ".yml", ".yaml", ".sh", ".example"}
LEGACY_IDENTITIES = ["AIP" + "-LIP", "aip" + "-lip", "aip" + "_lip", "AIP" + "_LIP", "aip" + "Lip"]
SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "OpenAI-style secret": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
}
MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def iter_files():
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in path.parts):
            continue
        if path.is_file():
            yield path


def fail(message: str) -> None:
    raise SystemExit(f"PUBLICATION AUDIT FAIL: {message}")


def main() -> int:
    files = list(iter_files())
    if not files:
        fail("source tree unexpectedly empty")

    junk = []
    for path in files:
        name = path.name
        if name == ".env" or path.suffix.lower() in {".pyc", ".pyo", ".sqlite", ".sqlite3", ".db", ".log", ".tmp"}:
            junk.append(str(path.relative_to(ROOT)))
    if junk:
        fail(f"runtime/build junk present: {junk[:12]}")

    empty = [str(p.relative_to(ROOT)) for p in files if p.stat().st_size == 0]
    if empty:
        fail(f"empty files present: {empty[:12]}")

    parse_counts = {"json": 0, "toml": 0, "yaml": 0}
    markdown_count = 0
    broken_links: list[str] = []
    secret_hits: list[str] = []
    legacy_hits: list[str] = []

    for path in files:
        suffix = path.suffix.lower()
        if suffix == ".json":
            json.loads(path.read_text(encoding="utf-8"))
            parse_counts["json"] += 1
        elif suffix == ".toml":
            tomllib.loads(path.read_text(encoding="utf-8"))
            parse_counts["toml"] += 1
        elif suffix in {".yml", ".yaml"}:
            yaml.safe_load(path.read_text(encoding="utf-8"))
            parse_counts["yaml"] += 1

        if suffix not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = str(path.relative_to(ROOT))
        for token in LEGACY_IDENTITIES:
            if token in text:
                legacy_hits.append(f"{rel}: {token}")
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                secret_hits.append(f"{rel}: {label}")

        if suffix == ".md":
            markdown_count += 1
            for raw_target in MARKDOWN_LINK.findall(text):
                target = raw_target.strip().split()[0].strip("<>")
                if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target = target.split("#", 1)[0].split("?", 1)[0]
                if not target:
                    continue
                resolved = (path.parent / target).resolve()
                try:
                    resolved.relative_to(ROOT.resolve())
                except ValueError:
                    broken_links.append(f"{rel} -> outside repository: {target}")
                    continue
                if not resolved.exists():
                    broken_links.append(f"{rel} -> {target}")

    if legacy_hits:
        fail(f"legacy project identity remains: {legacy_hits[:12]}")
    if secret_hits:
        fail(f"credential/private-key pattern detected: {secret_hits[:12]}")
    if broken_links:
        fail(f"broken local Markdown links: {broken_links[:12]}")

    # Current execution evidence must not leak the local audit container path.
    current_reports = list((ROOT / "reports").glob("*v0.4.5-alpha*.txt"))
    path_leaks = []
    for path in current_reports:
        body = path.read_text(encoding="utf-8", errors="replace")
        if "/mnt/data/" in body or "/home/oai/" in body:
            path_leaks.append(path.name)
    if path_leaks:
        fail(f"local container paths remain in current release evidence: {path_leaks}")

    print(
        "PUBLICATION AUDIT PASS: "
        f"files={len(files)}; json={parse_counts['json']}; toml={parse_counts['toml']}; "
        f"yaml={parse_counts['yaml']}; markdown={markdown_count}; broken_links=0; "
        "legacy_identity=0; credential_patterns=0; runtime_junk=0; empty_files=0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

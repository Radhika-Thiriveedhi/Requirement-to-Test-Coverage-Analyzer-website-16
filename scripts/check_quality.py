"""Offline AST, hygiene, and duplicate checker for TestMap."""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN_TOKEN = "lic" + "ens"
IGNORED_DIRS = {".git", "__pycache__", ".pytest_cache", "uploads", "generated_reports", "instance"}


def iter_repo_files(exts: set[str]):
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            if not exts or p.suffix.lower() in exts:
                yield p


def run_hygiene_checks() -> list[str]:
    issues: list[str] = []
    for p in iter_repo_files({".py"}):
        src = p.read_text(encoding="utf-8", errors="ignore")
        try:
            ast.parse(src, filename=str(p))
        except SyntaxError as exc:
            issues.append(f"SyntaxError in {p.name}: {exc}")
    for p in iter_repo_files(set()):
        if FORBIDDEN_TOKEN in p.name.lower() or FORBIDDEN_TOKEN in p.read_text(encoding="utf-8", errors="ignore").lower():
            issues.append(f"Restricted token hit in {p.relative_to(ROOT)}")
    for p in iter_repo_files({".js"}):
        js = p.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"\.(?:innerHTML|outerHTML)\s*=", js):
            issues.append(f"Unsafe DOM HTML sink in {p.relative_to(ROOT)}")
    return issues

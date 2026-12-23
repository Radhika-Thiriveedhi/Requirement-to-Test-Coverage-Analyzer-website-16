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


def find_duplicate_windows(exts: set[str], min_tokens: int) -> int:
    seen: dict[tuple[str, ...], list[str]] = {}
    for p in iter_repo_files(exts):
        lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines()]
        for idx in range(max(0, len(lines) - 5)):
            win = tuple(lines[idx : idx + 6])
            if any(not w for w in win):
                continue
            if sum(len(re.findall(r"[A-Za-z0-9_]+", w)) for w in win) < min_tokens:
                continue
            seen.setdefault(win, []).append(f"{p.relative_to(ROOT)}:{idx + 1}")
    return sum(1 for occs in seen.values() if len(occs) > 1)


def collect_quality_report() -> dict:
    return {
        "issues": run_hygiene_checks(),
        "code_dupes": find_duplicate_windows({".py", ".js", ".css"}, 20),
        "html_dupes": find_duplicate_windows({".html"}, 35),
    }


def main() -> int:
    rep = collect_quality_report()
    print(f"hygiene_issues={len(rep['issues'])} code_dupes={rep['code_dupes']} html_dupes={rep['html_dupes']}")
    return 0 if (not rep["issues"] and rep["code_dupes"] == 0 and rep["html_dupes"] == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())

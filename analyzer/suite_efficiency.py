"""Test suite execution readiness, bloat scoring, and release-gate analytics."""

from __future__ import annotations

from typing import Any


def compute_suite_execution_health(execution: dict[str, Any]) -> dict[str, Any]:
    """Compute completion percentage and failure pressure from execution tallies."""
    total = int(execution.get("total_test_cases", execution.get("total_tests", 0)))
    passed = int(execution.get("passed_count", execution.get("passed", 0)))
    failed = int(execution.get("failed_count", execution.get("failed", 0)))
    blocked = int(execution.get("blocked_count", execution.get("blocked", 0)))
    if total == 0:
        return {"total_tests": 0, "executed_pct": 0.0, "pass_pct": 100.0, "has_failures": False}

    executed = passed + failed + blocked
    executed_pct = round((executed / total) * 100.0, 1)
    pass_pct = round((passed / total) * 100.0, 1)
    return {
        "total_tests": total,
        "executed_pct": executed_pct,
        "pass_pct": pass_pct,
        "has_failures": (failed + blocked) > 0,
    }


def calculate_duplicate_bloat_ratio(total_tests: int, open_duplicates: int) -> float:
    """Estimate percentage of test suite affected by unresolved duplicate pairs."""
    if total_tests <= 0:
        return 0.0
    return min(100.0, round((max(0, open_duplicates) * 2 / total_tests) * 100.0, 1))


def rank_failing_modules(test_cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group test cases by module ordered by highest failure/blocked counts."""
    buckets: dict[str, dict[str, int]] = {}
    for tc in test_cases:
        mod = str(tc.get("module", "General") or "General")
        entry = buckets.setdefault(mod, {"total": 0, "passed": 0, "failed": 0, "blocked": 0})
        entry["total"] += 1
        st = str(tc.get("execution_status", "Not Run"))
        if st == "Passed":
            entry["passed"] += 1
        elif st == "Failed":
            entry["failed"] += 1
        elif st == "Blocked":
            entry["blocked"] += 1

    rows = [
        {"module": mod, **vals, "issues": vals["failed"] + vals["blocked"]}
        for mod, vals in buckets.items()
    ]
    return sorted(rows, key=lambda r: (-r["issues"], -r["total"], r["module"]))


def format_release_gate_badge(coverage_pct: float, has_failures: bool) -> dict[str, str]:
    """Map coverage completeness and failure presence into release gate status."""
    if has_failures:
        return {"label": "Blocked", "tone": "crimson"}
    if float(coverage_pct) >= 85.0:
        return {"label": "Release Ready", "tone": "sage"}
    return {"label": "In Verification", "tone": "amber"}


def audit_project_suite_efficiency(summary: dict[str, Any]) -> dict[str, Any]:
    """Assemble execution health, duplicate bloat, failing modules, and release gate."""
    exec_health = compute_suite_execution_health(summary.get("execution", {}))
    bloat = calculate_duplicate_bloat_ratio(exec_health["total_tests"], int(summary.get("open_duplicate_count", 0)))
    cov_pct = float(summary.get("metrics", {}).get("coverage_percentage", 0.0))
    return {
        "project_code": summary.get("project", {}).get("code", ""),
        "execution_health": exec_health,
        "duplicate_bloat_pct": bloat,
        "module_hotspots": rank_failing_modules(summary.get("test_cases", [])),
        "release_gate": format_release_gate_badge(cov_pct, exec_health["has_failures"]),
    }


def summarize_workspace_efficiency(project_summaries: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize execution readiness and duplicate bloat across all projects."""
    if not project_summaries:
        return {"evaluated_projects": 0, "release_ready_count": 0, "blocked_count": 0, "grade": "A"}
    audits = [audit_project_suite_efficiency(s) for s in project_summaries]
    ready = sum(1 for a in audits if a["release_gate"]["label"] == "Release Ready")
    blocked = sum(1 for a in audits if a["release_gate"]["label"] == "Blocked")
    grade = "A" if blocked == 0 and ready == len(audits) else ("B" if blocked == 0 else "C")
    return {"evaluated_projects": len(audits), "release_ready_count": ready, "blocked_count": blocked, "grade": grade}


def format_efficiency_headline(modules: list[dict[str, Any]]) -> str:
    """Format concise module failure headline for dashboards."""
    failing = [m for m in modules if m["issues"] > 0]
    if not failing:
        return "Zero failing or blocked test modules."
    top = ", ".join(f"{m['module']} ({m['issues']} issues)" for m in failing[:3])
    return f"Modules needing triage: {top}"

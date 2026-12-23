"""Tracks test case execution progress, pass rates, and module readiness."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def track_execution_progress(test_cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute execution counts, progress %, pass rate %, and module breakdown."""
    active = [tc for tc in test_cases if not tc.get("is_archived", 0)]
    total = len(active)
    counts = {"Passed": 0, "Failed": 0, "Blocked": 0, "Not Run": 0}
    module_buckets: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "Passed": 0, "Failed": 0, "Blocked": 0, "Not Run": 0}
    )

    for tc in active:
        st = tc.get("execution_status", "Not Run")
        if st not in counts:
            st = "Not Run"
        counts[st] += 1
        mod = tc.get("module") or "General"
        module_buckets[mod]["total"] += 1
        module_buckets[mod][st] += 1

    executed = counts["Passed"] + counts["Failed"] + counts["Blocked"]
    execution_progress_rate = round((executed / total) * 100.0, 1) if total else 0.0
    execution_pass_rate = round((counts["Passed"] / executed) * 100.0, 1) if executed else 0.0

    by_module = []
    for mod in sorted(module_buckets.keys()):
        b = module_buckets[mod]
        mod_exec = b["Passed"] + b["Failed"] + b["Blocked"]
        mod_pass = round((b["Passed"] / mod_exec) * 100.0, 1) if mod_exec else 0.0
        mod_prog = round((mod_exec / b["total"]) * 100.0, 1) if b["total"] else 0.0
        by_module.append(
            {
                "module": mod,
                **b,
                "executed": mod_exec,
                "progress_pct": mod_prog,
                "pass_rate_pct": mod_pass,
            }
        )

    return {
        "total_test_cases": total,
        "executed_count": executed,
        "passed_count": counts["Passed"],
        "failed_count": counts["Failed"],
        "blocked_count": counts["Blocked"],
        "not_run_count": counts["Not Run"],
        "execution_progress_rate": execution_progress_rate,
        "execution_pass_rate": execution_pass_rate,
        "by_module": by_module,
    }


def compute_execution_pass_rate(progress: dict) -> float:
    """Compute percentage of executed tests that achieved Passed status."""
    passed = int(progress.get("passed", 0))
    failed = int(progress.get("failed", 0))
    blocked = int(progress.get("blocked", 0))
    executed = passed + failed + blocked
    return round((passed / executed) * 100.0, 1) if executed > 0 else 0.0

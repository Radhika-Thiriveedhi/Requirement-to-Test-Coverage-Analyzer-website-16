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

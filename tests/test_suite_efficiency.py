"""Unit and API tests for test suite execution readiness and duplicate bloat."""

from analyzer.suite_efficiency import (
    calculate_duplicate_bloat_ratio,
    compute_suite_execution_health,
    format_efficiency_headline,
    format_release_gate_badge,
    rank_failing_modules,
    summarize_workspace_efficiency,
)


def test_execution_health_and_bloat_calculations():
    empty = compute_suite_execution_health({"total_tests": 0})
    assert empty["pass_pct"] == 100.0 and empty["has_failures"] is False
    mixed = compute_suite_execution_health({"total_tests": 4, "passed": 2, "failed": 1, "blocked": 1})
    assert mixed["executed_pct"] == 100.0 and mixed["has_failures"] is True
    assert calculate_duplicate_bloat_ratio(10, 2) == 40.0
    assert calculate_duplicate_bloat_ratio(0, 1) == 0.0

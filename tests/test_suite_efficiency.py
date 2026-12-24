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


def test_release_gate_and_module_ranking():
    assert format_release_gate_badge(90.0, False)["label"] == "Release Ready"
    assert format_release_gate_badge(90.0, True)["label"] == "Blocked"
    assert format_release_gate_badge(60.0, False)["label"] == "In Verification"
    mods = rank_failing_modules(
        [
            {"module": "UI", "execution_status": "Passed"},
            {"module": "Auth", "execution_status": "Failed"},
        ]
    )
    assert mods[0]["module"] == "Auth"
    assert "Auth" in format_efficiency_headline(mods)

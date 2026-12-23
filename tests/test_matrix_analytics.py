"""Unit and API tests for weighted requirement coverage matrix analytics."""

from analyzer.matrix_analytics import (
    calculate_change_impact_ratio,
    compute_uncovered_risk_density,
    compute_weighted_coverage_score,
    rank_uncovered_categories,
    summarize_workspace_coverage_posture,
)


def test_weighted_coverage_prioritizes_critical_items():
    reqs = [
        {"priority": "Critical", "coverage_status": "covered"},
        {"priority": "Low", "coverage_status": "uncovered"},
    ]
    res = compute_weighted_coverage_score(reqs)
    # 4 / (4 + 1) = 80.0% even though raw ratio is 50%
    assert res["weighted_coverage_pct"] == 80.0


def test_uncovered_risk_density_and_change_impact():
    assert compute_uncovered_risk_density([])["band"] == "Clear"
    dens = compute_uncovered_risk_density([{"coverage_status": "uncovered"}, {"coverage_status": "covered"}])
    assert dens["band"] == "Critical"
    assert calculate_change_impact_ratio([{"coverage_status": "needs_review"}])["impact_pct"] == 100.0

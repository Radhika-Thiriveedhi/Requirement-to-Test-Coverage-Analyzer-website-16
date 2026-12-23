"""Unit tests for traceability health auditing and orphan test ratios."""

from analyzer.traceability_auditor import audit_traceability_health, compute_orphan_test_ratio


def test_orphan_ratio_and_traceability_health():
    ratio = compute_orphan_test_ratio([{}, {}, {}, {}], [{}])
    assert ratio["orphan_pct"] == 25.0
    assert compute_orphan_test_ratio([], [])["orphan_pct"] == 0.0

    health = audit_traceability_health(
        {
            "metrics": {"coverage_percentage": 100.0},
            "test_cases": [{}],
            "orphan_test_cases": [],
            "analyzed_requirements": [{"coverage_status": "covered"}],
        }
    )
    assert health["healthy"] is True and health["needs_review_count"] == 0


def test_traceability_health_flags_impacted_mappings():
    rep = audit_traceability_health(
        {
            "metrics": {"coverage_percentage": 80.0},
            "test_cases": [{}, {}],
            "orphan_test_cases": [{}],
            "analyzed_requirements": [{"coverage_status": "needs_review"}],
        }
    )
    assert rep["healthy"] is False and rep["needs_review_count"] == 1

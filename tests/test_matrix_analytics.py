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


def test_rank_uncovered_categories_and_empty_ws():
    ranked = rank_uncovered_categories(
        [
            {"category": "UI", "total": 2, "uncovered": 1, "coverage_pct": 50.0},
            {"category": "Auth", "total": 4, "uncovered": 3, "coverage_pct": 25.0},
        ],
        limit=1,
    )
    assert len(ranked) == 1 and ranked[0]["category"] == "Auth"
    assert summarize_workspace_coverage_posture([])["project_count"] == 0


def test_coverage_analytics_api_endpoints(app_factory):
    client = app_factory("covanal").test_client()
    client.post("/projects/create", data={"code": "CA-1", "name": "Analytics"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Rotate tokens", "description": "Rotate signing keys daily", "priority": "Critical"})
    ws = client.get("/api/analytics/coverage").get_json()
    assert ws["ok"] is True and ws["coverage"]["project_count"] == 1
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    single = client.get(f"/api/projects/{pid}/coverage-analytics").get_json()
    assert single["ok"] is True and single["coverage"]["risk_density"]["exposed_requirements"] == 1


def test_missing_project_coverage_analytics_404(app_factory):
    assert app_factory("cov404").test_client().get("/api/projects/9999/coverage-analytics").status_code == 404


def test_weighted_coverage_fallback_weight():
    res = compute_weighted_coverage_score([{"priority": "Custom", "coverage_status": "covered"}])
    assert res["total_weight"] == 2 and res["weighted_coverage_pct"] == 100.0


def test_weighted_coverage_empty_safe():
    res = compute_weighted_coverage_score([])
    assert res["weighted_coverage_pct"] == 0.0


def test_count_pending_suggestions():
    from analyzer.matrix_analytics import count_pending_suggestions

    assert count_pending_suggestions([{"mapping_type": "suggested"}, {"mapping_type": "confirmed"}]) == 1


def test_coverage_analytics_headers(app_factory):
    resp = app_factory("covhdr").test_client().get("/api/analytics/coverage")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_summarize_project_coverage_empty_safe():
    from analyzer.matrix_analytics import summarize_project_coverage_analytics

    out = summarize_project_coverage_analytics({"project": {"code": "EMPTY"}})
    assert out["project_code"] == "EMPTY" and out["risk_density"]["band"] == "Clear"

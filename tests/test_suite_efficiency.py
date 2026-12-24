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


def test_efficiency_api_endpoints(app_factory):
    client = app_factory("effapi").test_client()
    client.post("/projects/create", data={"code": "EF-1", "name": "Efficiency Suite"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Check checkout", "module": "Checkout", "execution_status": "Failed"})
    ws = client.get("/api/analytics/suite-efficiency").get_json()
    assert ws["ok"] is True and ws["efficiency"]["blocked_count"] == 1
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    single = client.get(f"/api/projects/{pid}/efficiency-audit").get_json()
    assert single["ok"] is True and single["efficiency"]["release_gate"]["label"] == "Blocked"


def test_missing_project_efficiency_404(app_factory):
    assert app_factory("eff404").test_client().get("/api/projects/9999/efficiency-audit").status_code == 404


def test_retest_pass_unblocks_gate(app_factory):
    client = app_factory("retest").test_client()
    client.post("/projects/create", data={"code": "RT-1", "name": "Retest Suite"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Check login", "execution_status": "Failed"})
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    assert client.get(f"/api/projects/{pid}/efficiency-audit").get_json()["efficiency"]["release_gate"]["label"] == "Blocked"
    client.post("/test-cases/1/status", json={"execution_status": "Passed"})
    gate = client.get(f"/api/projects/{pid}/efficiency-audit").get_json()["efficiency"]["release_gate"]["label"]
    assert gate != "Blocked"


def test_empty_workspace_efficiency_grade_a():
    assert summarize_workspace_efficiency([]) == {"evaluated_projects": 0, "release_ready_count": 0, "blocked_count": 0, "grade": "A"}


def test_efficiency_endpoint_headers(app_factory):
    resp = app_factory("effhdr").test_client().get("/api/analytics/suite-efficiency")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_bloat_cap_and_clean_headline():
    assert calculate_duplicate_bloat_ratio(2, 5) == 100.0
    assert "Zero failing" in format_efficiency_headline([{"module": "Core", "issues": 0}])


def test_workspace_efficiency_grade_b():
    res = summarize_workspace_efficiency([{"project": {"code": "G1"}, "metrics": {"coverage_percentage": 50.0}, "execution": {"total_tests": 2, "passed": 2}, "open_duplicate_count": 0, "test_cases": []}])
    assert res["grade"] == "B" and res["blocked_count"] == 0


def test_blank_module_defaults_to_general():
    mods = rank_failing_modules([{"module": "", "execution_status": "Blocked"}])
    assert mods[0]["module"] == "General" and mods[0]["blocked"] == 1

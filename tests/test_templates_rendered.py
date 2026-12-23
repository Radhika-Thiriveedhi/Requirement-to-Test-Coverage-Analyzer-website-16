"""Rendered HTML sanity checks across empty and active TestMap pages."""


def test_all_primary_routes_render_cleanly_when_empty(app_factory):
    client = app_factory("emptyhtml").test_client()
    for path in ("/", "/dashboard", "/projects", "/requirements", "/test-cases", "/coverage-matrix", "/coverage-analysis", "/uncovered-requirements", "/duplicate-tests", "/testing-progress", "/reports"):
        resp = client.get(path)
        assert resp.status_code == 200


def test_active_project_views_include_code(app_factory):
    client = app_factory("acthtml").test_client()
    client.post("/projects/create", data={"code": "HDR-9", "name": "Header Suite"})
    for path in ("/coverage-matrix", "/reports", "/test-cases", "/uncovered-requirements"):
        assert b"HDR-9" in client.get(path).data


def test_coverage_analysis_empty_workspace(app_factory):
    resp = app_factory("emptcov").test_client().get("/coverage-analysis")
    assert resp.status_code == 200 and b"Create Project" in resp.data


def test_testing_progress_zero_cases(app_factory):
    client = app_factory("zeroexec").test_client()
    client.post("/projects/create", data={"code": "ZE-1", "name": "Zero Exec"})
    assert client.get("/testing-progress").status_code == 200

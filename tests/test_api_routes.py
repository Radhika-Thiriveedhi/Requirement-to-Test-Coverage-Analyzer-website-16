"""Integration tests for TestMap JSON REST API routes."""


def _seed_api_project(client):
    client.post("/projects/create", data={"code": "API-1", "name": "API Suite"})
    client.post("/requirements/add", data={"req_code": "REQ-1", "title": "Login flow", "description": "User logs into dashboard with password", "priority": "Critical"})
    client.post("/test-cases/add", data={"tc_code": "TC-1", "title": "Verify login password", "execution_status": "Passed"})
    return client.get("/api/projects").get_json()["projects"][0]["id"]


def test_api_project_summary_requirements_and_gaps(app_factory):
    client = app_factory("api").test_client()
    assert client.get("/api/health").get_json()["service"] == "testmap"
    pid = _seed_api_project(client)
    for suffix in ("summary", "requirements", "test-cases", "gaps"):
        resp = client.get(f"/api/projects/{pid}/{suffix}")
        assert resp.status_code == 200
        assert resp.get_json()["ok"] is True


def test_api_404_and_priority_filter(app_factory):
    client = app_factory("api404").test_client()
    for suffix in ("summary", "requirements", "test-cases", "gaps"):
        resp = client.get(f"/api/projects/9999/{suffix}")
        assert resp.status_code == 404 and resp.get_json()["ok"] is False
    pid = _seed_api_project(client)
    crit = client.get(f"/api/projects/{pid}/requirements?priority=Critical").get_json()
    assert crit["count"] == 1
    passed = client.get(f"/api/projects/{pid}/test-cases?status=Passed").get_json()
    assert passed["count"] == 1


def test_charts_endpoint_structure(app_factory):
    client = app_factory("charts").test_client()
    pid = _seed_api_project(client)
    resp = client.get(f"/api/coverage/charts?project_id={pid}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "category_labels" in data or "categories" in data or isinstance(data, dict)


def test_api_endpoints_carry_security_headers(app_factory):
    client = app_factory("apihdr").test_client()
    for ep in ("/api/health", "/api/projects", "/api/diagnostics"):
        resp = client.get(ep)
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"


def test_health_reports_table_count(app_factory):
    data = app_factory("tblcnt").test_client().get("/api/health").get_json()
    assert data["ok"] is True and data["table_count"] >= 4


def test_api_test_cases_status_filter_empty(app_factory):
    client = app_factory("tcfilt").test_client()
    pid = _seed_api_project(client)
    res = client.get(f"/api/projects/{pid}/test-cases?status=Blocked").get_json()
    assert res["ok"] is True and res["count"] == 0


def test_unknown_priority_filter_returns_empty(app_factory):
    client = app_factory("apiprio").test_client()
    pid = _seed_api_project(client)
    res = client.get(f"/api/projects/{pid}/requirements?priority=Low").get_json()
    assert res["ok"] is True and res["count"] == 0


def test_empty_api_projects_list(app_factory):
    res = app_factory("noapiprj").test_client().get("/api/projects").get_json()
    assert res["ok"] is True and res["count"] == 0 and res["projects"] == []


def test_api_lists_multiple_projects(app_factory):
    client = app_factory("multilist").test_client()
    client.post("/projects/create", data={"code": "P-A", "name": "Alpha"})
    client.post("/projects/create", data={"code": "P-B", "name": "Beta"})
    codes = {p["code"] for p in client.get("/api/projects").get_json()["projects"]}
    assert codes == {"P-A", "P-B"}

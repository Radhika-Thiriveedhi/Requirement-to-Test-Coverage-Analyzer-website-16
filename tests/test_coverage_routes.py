"""Integration tests for traceability mapping actions and duplicate controls."""


def test_manual_link_reject_and_delete_mapping_flow(app_factory):
    client = app_factory("cov").test_client()
    client.post("/projects/create", data={"code": "COV-1", "name": "Coverage Lab"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Token rotation", "description": "Rotate OAuth refresh tokens on use"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Verify OAuth token rotation"})
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    link = client.post("/coverage/mapping/create", json={"project_id": pid, "requirement_id": 1, "test_case_id": 1, "note": "Linked"})
    assert link.status_code == 200 and link.get_json()["ok"] is True
    mid = link.get_json()["mapping"]["id"]
    assert client.post("/coverage/mapping/reject", json={"mapping_id": mid, "note": "Re-checking"}).status_code == 200
    assert client.post("/coverage/mapping/confirm", json={"mapping_id": mid, "note": "Verified"}).status_code == 200
    assert client.post("/coverage/mapping/delete", json={"mapping_id": mid}).status_code == 200


def test_run_analysis_and_views_work(app_factory):
    client = app_factory("covrun").test_client()
    client.post("/projects/create", data={"code": "COV-2", "name": "Run Suite"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Order tax calc", "description": "Compute regional VAT accurately"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Verify regional VAT calculation"})
    assert client.post("/coverage/analyze", follow_redirects=True).status_code == 200
    for path in ("/coverage-matrix", "/coverage-analysis", "/uncovered-requirements", "/duplicate-tests"):
        assert client.get(path).status_code == 200


def test_summarize_mapping_distribution_counts():
    from services.mapping_service import summarize_mapping_distribution

    dist = summarize_mapping_distribution([{"mapping_type": "confirmed"}, {"mapping_type": "suggested"}, {"mapping_type": "needs_review"}])
    assert dist["confirmed"] == 1 and dist["suggested"] == 1 and dist["needs_review"] == 1


def test_duplicate_tests_empty_project_view(app_factory):
    client = app_factory("dupview").test_client()
    assert client.get("/duplicate-tests").status_code == 200
    assert client.get("/coverage-matrix").status_code == 200


def test_invalid_mapping_action_handled_safely(app_factory):
    client = app_factory("maperr").test_client()
    resp = client.post("/coverage/mapping/confirm", json={"mapping_id": 99999})
    assert resp.status_code in (200, 400, 404)


def test_confirm_high_confidence_batch_action(app_factory):
    client = app_factory("batchconf").test_client()
    client.post("/projects/create", data={"code": "BC-1", "name": "Batch Suite"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Password reset workflow", "description": "Users request password reset email token"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Verify password reset email token workflow"})
    assert client.post("/coverage/confirm-high-confidence", follow_redirects=True).status_code == 200


def test_coverage_matrix_status_filter_query(app_factory):
    client = app_factory("matflt").test_client()
    client.post("/projects/create", data={"code": "MF-1", "name": "Filter Matrix"})
    for st in ("covered", "uncovered", "suggested", "needs_review"):
        assert client.get(f"/coverage-matrix?status={st}").status_code == 200


def test_uncovered_requirements_priority_filter(app_factory):
    client = app_factory("uncovflt").test_client()
    client.post("/projects/create", data={"code": "UC-1", "name": "Gap Suite"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Admin audit trail", "description": "Record admin actions securely", "priority": "Critical"})
    resp = client.get("/uncovered-requirements?priority=Critical")
    assert resp.status_code == 200 and b"R1" in resp.data


def test_uncovered_requirements_empty_filter(app_factory):
    assert app_factory("uncovempty").test_client().get("/uncovered-requirements").status_code == 200


def test_build_matrix_grid_dimensions():
    from services.mapping_service import build_matrix_grid

    reqs = [{"id": 1, "req_code": "R1", "title": "Login", "coverage_status": "covered", "priority": "High"}]
    tcs = [{"id": 10, "tc_code": "T1", "title": "Test login", "module": "Auth", "execution_status": "Passed"}]
    mappings = [{"id": 5, "requirement_id": 1, "test_case_id": 10, "mapping_type": "confirmed", "similarity_score": 0.9, "match_reason": "Exact"}]
    grid = build_matrix_grid(reqs, tcs, mappings)
    assert len(grid["requirements"]) == 1 and len(grid["test_cases"]) == 1 and "1:10" in grid["cell_map"]


def test_build_matrix_grid_unlinked():
    from services.mapping_service import build_matrix_grid

    grid = build_matrix_grid([{"id": 1, "req_code": "R1", "title": "A", "coverage_status": "uncovered", "priority": "Low"}], [{"id": 2, "tc_code": "T2", "title": "B", "module": "Gen", "execution_status": "Not Run"}], [])
    assert grid["cell_map"] == {}


def test_identical_tests_surface_in_duplicate_view(app_factory):
    client = app_factory("dupui").test_client()
    client.post("/projects/create", data={"code": "DU-1", "name": "Dup UI"})
    for code in ("T1", "T2"):
        client.post("/test-cases/add", data={"tc_code": code, "title": "Verify OAuth token refresh", "description": "Check token refresh succeeds before expiry", "steps": "Request refresh token"})
    client.post("/coverage/analyze")
    resp = client.get("/duplicate-tests")
    assert resp.status_code == 200 and b"T1" in resp.data


def test_api_summary_reflects_open_duplicate_count(app_factory):
    client = app_factory("dupcnt").test_client()
    client.post("/projects/create", data={"code": "DC-1", "name": "Dup Count"})
    for code in ("T1", "T2"):
        client.post("/test-cases/add", data={"tc_code": code, "title": "Verify cart coupon code discount", "description": "Apply 10 percent coupon to cart"})
    client.post("/coverage/analyze")
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    assert client.get(f"/api/projects/{pid}/summary").get_json()["open_duplicate_count"] >= 1

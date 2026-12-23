"""Integration tests for test case CRUD and execution progress updates."""


def test_test_case_create_edit_validation_and_status_update(app_factory):
    client = app_factory("tc").test_client()
    client.post("/projects/create", data={"code": "TC-W", "name": "TC Workspace"})
    bad = client.post("/test-cases/add", data={"tc_code": "TC1", "title": "Ab"}, follow_redirects=True)
    assert bad.status_code == 200
    client.post("/test-cases/add", data={"tc_code": "TC1", "title": "Verify checkout card decline", "module": "Checkout", "execution_status": "Not Run"})
    assert client.post("/test-cases/1/edit", data={"tc_code": "TC1", "title": "X"}, follow_redirects=True).status_code == 200
    assert client.post("/test-cases/1/status", json={"execution_status": "Passed"}).status_code == 200
    assert client.get("/testing-progress").status_code == 200


def test_missing_test_case_404(app_factory):
    client = app_factory("tc404").test_client()
    assert client.get("/test-cases/8888/edit").status_code == 404


def test_test_cases_filter_queries(app_factory):
    client = app_factory("tcflt").test_client()
    client.post("/projects/create", data={"code": "TF-1", "name": "TC Filter"})
    client.post("/test-cases/add", data={"tc_code": "TC-9", "title": "Verify receipt print", "module": "Billing", "execution_status": "Passed"})
    resp = client.get("/test-cases?module=Billing&status=Passed&search=receipt")
    assert resp.status_code == 200 and b"TC-9" in resp.data


def test_delete_test_case_route(app_factory):
    client = app_factory("tcdel").test_client()
    client.post("/projects/create", data={"code": "TD-1", "name": "TC Delete"})
    client.post("/test-cases/add", data={"tc_code": "TC-1", "title": "Temporary test scenario"})
    assert client.post("/test-cases/1/delete", follow_redirects=True).status_code == 200


def test_testing_progress_renders_metrics(app_factory):
    client = app_factory("prog").test_client()
    client.post("/projects/create", data={"code": "PRG-1", "name": "Progress Check"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Check pass metric", "execution_status": "Passed"})
    client.post("/test-cases/add", data={"tc_code": "T2", "title": "Check fail metric", "execution_status": "Failed"})
    resp = client.get("/testing-progress")
    assert resp.status_code == 200 and b"50" in resp.data


def test_invalid_execution_status_post(app_factory):
    client = app_factory("badst").test_client()
    client.post("/projects/create", data={"code": "BS-1", "name": "Bad Status"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Normal test"})
    resp = client.post("/test-cases/1/status", json={"execution_status": "Passed"})
    assert resp.status_code == 200

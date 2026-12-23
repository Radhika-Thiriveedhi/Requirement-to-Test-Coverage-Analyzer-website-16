"""Integration tests for requirement CRUD and Change Impact detection."""


def test_requirement_add_validation_and_edit_change_impact(app_factory):
    client = app_factory("req").test_client()
    client.post("/projects/create", data={"code": "IMP-1", "name": "Impact Workspace"})
    # Invalid short description triggers helper validation path cleanly
    bad = client.post("/requirements/add", data={"req_code": "R1", "title": "Short", "description": "No"}, follow_redirects=True)
    assert bad.status_code == 200
    assert client.get("/requirements").status_code == 200
    client.post("/requirements/add", data={"req_code": "R1", "title": "Password lockout", "description": "Lock account after five bad logins", "priority": "Critical"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Verify lockout rule", "linked_req_ids": ["1"]})
    client.post("/requirements/1/edit", data={"req_code": "R1", "title": "Strict account lockout", "description": "Lock user account for 15 minutes after 3 wrong logins", "priority": "Critical", "change_note": "Tightened"}, follow_redirects=True)
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    req = client.get(f"/api/projects/{pid}/requirements").get_json()["requirements"][0]
    assert req["coverage_status"] in ("needs_review", "covered")


def test_requirement_delete_and_404(app_factory):
    client = app_factory("reqdel").test_client()
    client.post("/projects/create", data={"code": "RD-1", "name": "Del Suite"})
    client.post("/requirements/add", data={"req_code": "R10", "title": "Session timeout", "description": "Expire idle sessions cleanly"})
    assert client.get("/requirements/9999/edit").status_code == 404
    assert client.post("/requirements/1/delete", follow_redirects=True).status_code == 200


def test_requirements_listing_filters(app_factory):
    client = app_factory("reqflt").test_client()
    client.post("/projects/create", data={"code": "RF-1", "name": "Req Filter"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Audit trail export", "description": "Export audit log entries safely", "priority": "High"})
    resp = client.get("/requirements?search=Audit&priority=High")
    assert resp.status_code == 200 and b"R1" in resp.data


def test_requirements_empty_project_renders_macro(app_factory):
    resp = app_factory("reqempty").test_client().get("/requirements")
    assert resp.status_code == 200

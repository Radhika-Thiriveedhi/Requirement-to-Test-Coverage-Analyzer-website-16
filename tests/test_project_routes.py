"""Integration tests for project directory CRUD and snapshot capture routes."""


def test_project_create_edit_snapshot_and_delete(app_factory):
    client = app_factory("prj").test_client()
    assert client.post("/projects/create", data={"code": "P-10", "name": "Billing Portal"}, follow_redirects=True).status_code == 200
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    assert client.get(f"/projects/{pid}").status_code == 200
    assert client.post(f"/projects/{pid}/update", data={"name": "Billing v2", "version": "v2.0", "owner": "QA", "status": "Active"}, follow_redirects=True).status_code == 200
    assert client.post(f"/projects/{pid}/snapshot", data={"snapshot_label": "Baseline"}, follow_redirects=True).status_code == 200
    assert client.post(f"/projects/{pid}/delete", follow_redirects=True).status_code == 200
    assert client.get("/api/projects").get_json()["count"] == 0


def test_project_invalid_name_rejected(app_factory):
    client = app_factory("prjbad").test_client()
    resp = client.post("/projects/create", data={"code": "BAD", "name": "A"}, follow_redirects=True)
    assert resp.status_code == 200
    assert client.get("/api/projects").get_json()["count"] == 0


def test_project_context_switching(app_factory):
    client = app_factory("switch").test_client()
    client.post("/projects/create", data={"code": "S1", "name": "Alpha"})
    client.post("/projects/create", data={"code": "S2", "name": "Beta"})
    projects = client.get("/api/projects").get_json()["projects"]
    assert len(projects) == 2
    for prj in projects:
        resp = client.get(f"/requirements?project_id={prj['id']}")
        assert resp.status_code == 200 and prj["code"].encode() in resp.data


def test_unknown_project_id_404(app_factory):
    assert app_factory("p404").test_client().get("/projects/8888").status_code == 404

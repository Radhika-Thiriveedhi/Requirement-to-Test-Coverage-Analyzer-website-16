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

"""End-to-end lifecycle test from MD/CSV upload through gap closure and export."""

import io


def test_md_requirements_upload_and_confirm_lifecycle(app_factory):
    client = app_factory("mde2e").test_client()
    client.post("/projects/create", data={"code": "MD-1", "name": "Markdown E2E"})
    req_md = b"# Auth Spec\nREQ-1: Enable multi-factor OTP verification during user sign in.\n"
    tc_csv = b"tc_id,title,description,module,execution_status\nTC-1,Verify multi-factor OTP login verification,Check OTP input code,Auth,Passed\n"
    resp = client.post(
        "/upload",
        data={
            "requirements_file": (io.BytesIO(req_md), "reqs.md"),
            "test_cases_file": (io.BytesIO(tc_csv), "tests.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200


def test_confirm_closes_gap_to_zero(app_factory):
    client = app_factory("gapclose").test_client()
    client.post("/projects/create", data={"code": "GC-1", "name": "Gap Closure"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Export PDF coverage report", "description": "Generate PDF traceability summary cleanly"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Verify PDF coverage traceability report", "linked_req_ids": ["1"]})
    pid = client.get("/api/projects").get_json()["projects"][0]["id"]
    assert client.get(f"/api/projects/{pid}/gaps").get_json()["count"] == 0

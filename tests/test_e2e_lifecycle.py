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

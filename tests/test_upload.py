"""End-to-end Flask route, file upload, matrix API, and report download tests."""

from __future__ import annotations

import io
from pathlib import Path

import pytest

from app import create_app
from config import TestingConfig


@pytest.fixture
def client(tmp_path):
    class LocalTestConfig(TestingConfig):
        INSTANCE_DIR = tmp_path / "instance"
        UPLOAD_FOLDER = tmp_path / "uploads"
        REPORTS_FOLDER = tmp_path / "reports"
        DATABASE_PATH = tmp_path / "instance" / "test_app.db"
        SAMPLE_DATA_DIR = Path(__file__).resolve().parent.parent / "sample_data"

    app = create_app(LocalTestConfig)
    with app.test_client() as test_client:
        yield test_client, app


def test_full_project_upload_matrix_and_reports_flow(client):
    c, app = client

    # 1. Create a project
    res = c.post(
        "/projects/create",
        data={
            "code": "E2E-1",
            "name": "End-to-End QA Suite",
            "version": "v1.0",
            "owner": "QA Lead",
            "status": "Active",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"End-to-End QA Suite" in res.data

    # 2. Upload CSV requirements and test cases together
    req_csv = (
        "req_id,title,description,category,priority\n"
        "REQ-01,User registration,User should be able to register,Auth,Critical\n"
        "REQ-02,User logout,User should be able to log out,Auth,High\n"
    ).encode("utf-8")
    tc_csv = (
        "tc_id,title,description,module,execution_status\n"
        "TC-01,Verify user registration,Verify registration form submission,Auth,Passed\n"
    ).encode("utf-8")

    upload_res = c.post(
        "/upload",
        data={
            "requirements_file": (io.BytesIO(req_csv), "reqs.csv"),
            "test_cases_file": (io.BytesIO(tc_csv), "tests.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert upload_res.status_code == 200
    assert b"REQ-01" in upload_res.data
    assert b"TC-01" in upload_res.data

    # 3. Confirm suggested match via batch action and check 50% coverage (1 of 2)
    confirm_res = c.post("/coverage/confirm-high-confidence", follow_redirects=True)
    assert confirm_res.status_code == 200
    assert b"50.0%" in confirm_res.data

    # 4. Inline JSON execution status update
    status_res = c.post(
        "/test-cases/1/status",
        json={"execution_status": "Failed"},
    )
    assert status_res.status_code == 200
    assert status_res.get_json()["test_case"]["execution_status"] == "Failed"

    # 5. Charts API and pages render cleanly
    assert c.get("/api/coverage/charts").status_code == 200
    for route in (
        "/",
        "/dashboard",
        "/projects",
        "/requirements",
        "/test-cases",
        "/coverage-matrix",
        "/coverage-analysis",
        "/uncovered-requirements",
        "/duplicate-tests",
        "/testing-progress",
        "/reports",
    ):
        page = c.get(route)
        assert page.status_code == 200, f"Route {route} failed with {page.status_code}"

    # 6. Export PDF, Excel, and CSV reports
    pdf_res = c.post("/reports/generate", data={"format": "pdf", "download_now": "1"})
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF")

    xlsx_res = c.post("/reports/generate", data={"format": "excel", "download_now": "1"})
    assert xlsx_res.status_code == 200
    assert xlsx_res.data[:2] == b"PK"

    csv_res = c.post("/reports/generate", data={"format": "csv_gaps", "download_now": "1"})
    assert csv_res.status_code == 200
    assert b"REQ-02" in csv_res.data

    # 7. 404 check
    assert c.get("/projects/999999").status_code == 404


def test_reject_unsupported_extension_on_upload(client):
    c, _app = client
    c.post("/projects/create", data={"code": "UP-1", "name": "Upload Guard"})
    resp = c.post("/upload", data={"requirements_file": (io.BytesIO(b"binary"), "bad.bin")}, content_type="multipart/form-data", follow_redirects=True)
    assert resp.status_code == 200


def test_empty_upload_submission_safe(client):
    c, _app = client
    c.post("/projects/create", data={"code": "UP-2", "name": "Empty Upload Guard"})
    resp = c.post("/upload", data={}, content_type="multipart/form-data", follow_redirects=True)
    assert resp.status_code == 200

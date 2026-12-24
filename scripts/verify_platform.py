"""Offline end-to-end smoke verification runner for TestMap."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from config import BASE_DIR, TestingConfig


def run_smoke_verification() -> dict:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)

        class SmokeCfg(TestingConfig):
            INSTANCE_DIR = root / "instance"
            UPLOAD_FOLDER = root / "uploads"
            REPORTS_FOLDER = root / "reports"
            DATABASE_PATH = INSTANCE_DIR / "smoke.db"
            SAMPLE_DATA_DIR = BASE_DIR / "sample_data"

        client = create_app(SmokeCfg).test_client()
        for route in ("/", "/dashboard", "/projects", "/requirements", "/test-cases", "/coverage-matrix", "/reports", "/api/health"):
            resp = client.get(route)
            if resp.status_code != 200:
                raise RuntimeError(f"Smoke GET {route} failed: {resp.status_code}")
        client.post("/projects/create", data={"code": "SMK-1", "name": "Smoke Suite"})
        client.post("/requirements/add", data={"req_code": "R1", "title": "Auth token check", "description": "Verify auth tokens expire properly"})
        client.post("/test-cases/add", data={"tc_code": "T1", "title": "Test token expiry", "linked_req_ids": ["1"]})
        pdf = client.post("/reports/generate", data={"format": "pdf", "download_now": "1"})
        if not pdf.data.startswith(b"%PDF-"):
            raise RuntimeError("PDF export did not start with %PDF-")
        projects = client.get("/api/projects").get_json()["projects"]
        pid = projects[0]["id"]
        for extra in ("/api/analytics/coverage", "/api/analytics/suite-efficiency", f"/api/projects/{pid}/coverage-analytics", f"/api/projects/{pid}/efficiency-audit"):
            if client.get(extra).status_code != 200:
                raise RuntimeError(f"Smoke GET {extra} failed")
        return {"ok": True, "project_code": projects[0]["code"], "total_projects": len(projects), "analytics_checked": True}


def main() -> int:
    res = run_smoke_verification()
    print(f"smoke_complete={res['ok']} project_code={res['project_code']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

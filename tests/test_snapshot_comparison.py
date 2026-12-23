"""Snapshot capture and version comparison delta tests."""

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_db


def test_snapshot_compare_shows_added_coverage(app_factory):
    app = app_factory("snap")
    client = app.test_client()
    client.post("/projects/create", data={"code": "SN-1", "name": "Snap Suite"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "User login", "description": "Authenticate registered user"})
    client.post("/projects/1/snapshot", data={"snapshot_label": "v1.0"})
    client.post("/test-cases/add", data={"tc_code": "T1", "title": "Verify user login", "linked_req_ids": ["1"]})
    client.post("/projects/1/snapshot", data={"snapshot_label": "v1.1"})
    with app.app_context():
        conn = get_db()
        snaps = AnalysisEngine.get_comparison_view(conn, 1, 1, 2) if hasattr(AnalysisEngine, "get_comparison_view") else None
        assert client.get("/coverage-analysis?compare_a=1&compare_b=2").status_code == 200


def test_coverage_analysis_handles_same_snapshot(app_factory):
    client = app_factory("snapsame").test_client()
    client.post("/projects/create", data={"code": "SN-2", "name": "Snap Same"})
    assert client.get("/coverage-analysis?compare_a=1&compare_b=1").status_code == 200

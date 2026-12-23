"""Tests for coverage metrics, gap prioritization, change impact, and snapshot comparison."""

from __future__ import annotations

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_connection, init_db
from services.mapping_service import confirm_mapping
from services.project_service import create_project, load_auth_example_project
from services.requirement_service import create_requirement, update_requirement


def test_auth_example_yields_exact_80_percent_coverage(tmp_path):
    db_path = tmp_path / "test.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        pid = load_auth_example_project(conn)
        summary = AnalysisEngine.build_project_summary(conn, pid)
        m = summary["metrics"]
        assert m["total_requirements"] == 5
        assert m["covered_requirements"] == 4
        assert m["uncovered_requirements"] == 1
        assert m["coverage_percentage"] == 80.0
        assert summary["gaps"][0]["req_code"] == "REQ-05"
    finally:
        conn.close()


def test_suggestions_never_count_as_confirmed_until_reviewed(tmp_path):
    db_path = tmp_path / "test_confirm.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        pid = create_project(conn, "DEMO-1", "Demo Project")
        req_id = create_requirement(
            conn, pid, "REQ-01", "User registration", "User should be able to register", priority="Critical"
        )
        from services.test_case_service import create_test_case
        create_test_case(conn, pid, "TC-01", "Verify user registration", "Verify new user registration")

        report = AnalysisEngine.run_full_analysis(conn, pid, save_snapshot=True)
        assert report["metrics"]["coverage_percentage"] == 0.0
        assert report["metrics"]["potential_coverage_percentage"] == 100.0
        assert len(report["pending_suggestions"]) == 1

        confirm_mapping(conn, int(report["pending_suggestions"][0]["id"]))
        after = AnalysisEngine.build_project_summary(conn, pid)
        assert after["metrics"]["coverage_percentage"] == 100.0

        # Editing requirement wording triggers Change Impact review
        impacted = update_requirement(
            conn,
            req_id=req_id,
            req_code="REQ-01",
            title="User registration with email OTP",
            description="User should be able to register and verify email OTP code",
            category="Authentication",
            priority="Critical",
            change_note="Added mandatory OTP check",
        )
        assert impacted == 1
        post_edit = AnalysisEngine.build_project_summary(conn, pid)
        assert post_edit["analyzed_requirements"][0]["coverage_status"] == "needs_review"
    finally:
        conn.close()


def test_version_snapshot_comparison(tmp_path):
    db_path = tmp_path / "test_cmp.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        pid = load_auth_example_project(conn)
        from models.analysis_model import AnalysisModel
        snaps = AnalysisModel.list_snapshots(conn, pid)
        assert len(snaps) >= 2
        cmp_data = AnalysisEngine.compare_snapshots(snaps[1], snaps[0])
        assert cmp_data["coverage_delta"] == 40.0
        assert len(cmp_data["newly_covered"]) >= 1
    finally:
        conn.close()


def test_coverage_calculator_category_sums():
    from analyzer.coverage_calculator import calculate_coverage_metrics

    m = calculate_coverage_metrics(
        [
            {"coverage_status": "covered", "category": "Auth", "priority": "Critical"},
            {"coverage_status": "uncovered", "category": "Billing", "priority": "High"},
        ]
    )
    assert m["total_requirements"] == 2
    assert m["coverage_percentage"] == 50.0


def test_empty_requirements_metrics_zero():
    from analyzer.coverage_calculator import calculate_coverage_metrics

    m = calculate_coverage_metrics([])
    assert m["total_requirements"] == 0 and m["coverage_percentage"] == 0.0


def test_priority_breakdown_percentages():
    from analyzer.coverage_calculator import calculate_coverage_metrics

    m = calculate_coverage_metrics(
        [
            {"coverage_status": "covered", "category": "Auth", "priority": "Critical"},
            {"coverage_status": "uncovered", "category": "UI", "priority": "Low"},
        ]
    )
    by_p = {row["priority"]: row for row in m["by_priority"]}
    assert by_p["Critical"]["coverage_pct"] == 100.0
    assert by_p["Low"]["coverage_pct"] == 0.0


def test_potential_coverage_includes_suggested():
    from analyzer.coverage_calculator import calculate_coverage_metrics

    m = calculate_coverage_metrics(
        [
            {"coverage_status": "suggested", "category": "Auth", "priority": "High"},
            {"coverage_status": "uncovered", "category": "Auth", "priority": "High"},
        ]
    )
    assert m["coverage_percentage"] == 0.0 and m["potential_coverage_percentage"] == 50.0


def test_orphan_test_cases_identified():
    from analyzer.coverage_analyzer import analyze_coverage

    reqs = [{"id": 1, "req_code": "R1", "title": "Login", "description": "Sign in", "category": "Auth", "priority": "High", "version": 1, "impact_flag": 0}]
    tcs = [
        {"id": 1, "tc_code": "T1", "title": "Test login", "module": "Auth", "execution_status": "Passed", "is_archived": 0},
        {"id": 2, "tc_code": "T2", "title": "Unused script", "module": "Legacy", "execution_status": "Not Run", "is_archived": 0},
    ]
    mappings = [{"id": 1, "requirement_id": 1, "test_case_id": 1, "mapping_type": "confirmed", "similarity_score": 0.9, "match_reason": "Manual"}]
    cov = analyze_coverage(reqs, tcs, mappings)
    assert [o["tc_code"] for o in cov["orphan_test_cases"]] == ["T2"]


def test_analyze_coverage_zero_tests():
    from analyzer.coverage_analyzer import analyze_coverage

    cov = analyze_coverage([{"id": 1, "req_code": "R1", "title": "A", "description": "B", "category": "Func", "priority": "Low", "version": 1, "impact_flag": 0}], [], [])
    assert cov["status_counts"]["uncovered"] == 1

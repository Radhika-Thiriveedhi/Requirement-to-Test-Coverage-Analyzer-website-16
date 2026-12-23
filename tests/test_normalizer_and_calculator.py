"""Unit tests for requirement normalization, execution progress, and gap scoring."""

from analyzer.gap_detector import detect_coverage_gaps
from analyzer.progress_tracker import track_execution_progress
from analyzer.requirement_normalizer import normalize_requirement_text


def test_normalizer_and_execution_progress_tracker():
    norm = normalize_requirement_text("OAuth Token Rotation", "Users authenticate via multi-factor OAuth tokens!")
    assert norm and "token" in norm.lower()
    prog = track_execution_progress(
        [
            {"execution_status": "Passed"},
            {"execution_status": "Failed"},
            {"execution_status": "Blocked"},
            {"execution_status": "Not Run"},
        ]
    )
    assert prog["total_test_cases"] == 4 and prog["passed_count"] == 1 and prog["failed_count"] == 1


def test_gap_detector_orders_critical_first():
    gaps = detect_coverage_gaps(
        [
            {"id": 1, "req_code": "R1", "title": "Footer copyright year", "description": "Display 2026", "category": "UI", "priority": "Low", "coverage_status": "uncovered", "suggested_count": 0},
            {"id": 2, "req_code": "R2", "title": "Payment encryption", "description": "Encrypt payment token payload", "category": "Security", "priority": "Critical", "coverage_status": "uncovered", "suggested_count": 0},
        ]
    )
    assert [g["req_code"] for g in gaps] == ["R2", "R1"]


def test_compute_execution_pass_rate_edges():
    from analyzer.progress_tracker import compute_execution_pass_rate

    assert compute_execution_pass_rate({"passed": 0, "failed": 0, "blocked": 0}) == 0.0
    assert compute_execution_pass_rate({"passed": 3, "failed": 1, "blocked": 0}) == 75.0


def test_normalizer_folds_plurals_and_synonyms():
    a = normalize_requirement_text("Users payments", "Validate users authentication payments")
    b = normalize_requirement_text("User payment", "Validate user authentication payment")
    assert len(set(a.split()) & set(b.split())) >= 2


def test_normalizer_blank_text():
    assert normalize_requirement_text("   ", "   ") == ""


def test_gap_sensitive_keyword_boost():
    gaps = detect_coverage_gaps(
        [
            {"id": 1, "req_code": "R-GEN", "title": "Update copyright", "description": "Minor text update", "category": "UI", "priority": "Medium", "coverage_status": "uncovered", "suggested_count": 0},
            {"id": 2, "req_code": "R-SEC", "title": "Billing password lock", "description": "Encrypt payment session", "category": "Security", "priority": "Medium", "coverage_status": "uncovered", "suggested_count": 0},
        ]
    )
    assert gaps[0]["req_code"] == "R-SEC"


def test_covered_requirement_excluded_from_gaps():
    assert detect_coverage_gaps([{"id": 1, "req_code": "R1", "title": "Covered", "description": "Done", "category": "Core", "priority": "High", "coverage_status": "covered"}]) == []

"""Tests for smart requirement-to-test suggestion matching."""

from __future__ import annotations

from analyzer.test_case_matcher import match_requirements_to_tests


def test_smart_matcher_matches_core_auth_example_and_leaves_logout_unmatched():
    requirements = [
        {"id": 1, "req_code": "REQ-01", "title": "User registration", "description": "User should be able to register", "category": "Authentication"},
        {"id": 2, "req_code": "REQ-02", "title": "User login", "description": "User should be able to log in", "category": "Authentication"},
        {"id": 3, "req_code": "REQ-03", "title": "Password reset", "description": "User should be able to reset password", "category": "Authentication"},
        {"id": 4, "req_code": "REQ-04", "title": "Profile update", "description": "User should be able to update profile", "category": "Account"},
        {"id": 5, "req_code": "REQ-05", "title": "User logout", "description": "User should be able to log out", "category": "Authentication"},
    ]
    test_cases = [
        {"id": 11, "tc_code": "TC-01", "title": "Verify user registration", "description": "Verify user registration", "steps": "", "expected_result": "", "module": "Authentication"},
        {"id": 12, "tc_code": "TC-02", "title": "Verify login with valid credentials", "description": "Verify login with valid credentials", "steps": "", "expected_result": "", "module": "Authentication"},
        {"id": 13, "tc_code": "TC-03", "title": "Verify password reset", "description": "Verify password reset", "steps": "", "expected_result": "", "module": "Authentication"},
        {"id": 14, "tc_code": "TC-04", "title": "Verify profile update", "description": "Verify profile update", "steps": "", "expected_result": "", "module": "Account"},
    ]

    suggestions = match_requirements_to_tests(requirements, test_cases, threshold=0.28)
    best_by_req = {}
    for s in suggestions:
        best_by_req.setdefault(s["requirement_id"], []).append(s)

    assert best_by_req[1][0]["test_case_id"] == 11
    assert best_by_req[2][0]["test_case_id"] == 12
    assert best_by_req[3][0]["test_case_id"] == 13
    assert best_by_req[4][0]["test_case_id"] == 14
    assert 5 not in best_by_req
    assert all(s["mapping_type"] == "suggested" for s in suggestions)


def test_synonym_matching_auth_login():
    from analyzer.test_case_matcher import match_requirements_to_tests

    reqs = [{"id": 1, "req_code": "R1", "title": "User sign in", "description": "Authenticate user with valid credentials", "normalized_text": "user sign in authenticate valid credentials"}]
    tcs = [{"id": 1, "tc_code": "T1", "title": "Verify user login credentials", "description": "Check login authentication works", "steps": "", "expected_result": "", "module": "Auth", "is_archived": 0}]
    matches = match_requirements_to_tests(reqs, tcs, threshold=0.20)
    assert len(matches) == 1


def test_unrelated_pairs_do_not_match():
    from analyzer.test_case_matcher import match_requirements_to_tests

    reqs = [{"id": 1, "req_code": "R1", "title": "Invoice PDF margin", "description": "Format page header borders", "normalized_text": "invoice pdf margin page header borders"}]
    tcs = [{"id": 1, "tc_code": "T1", "title": "Verify OAuth token expiry", "description": "Revoke expired JWT bearer session", "steps": "", "expected_result": "", "module": "Security", "is_archived": 0}]
    assert match_requirements_to_tests(reqs, tcs, threshold=0.50) == []

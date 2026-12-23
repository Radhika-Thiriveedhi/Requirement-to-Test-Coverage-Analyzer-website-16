"""Tests for duplicate and overlapping test case detection."""

from __future__ import annotations

from analyzer.duplicate_detector import detect_duplicate_tests


def test_duplicate_detector_flags_similar_and_skips_distinct():
    test_cases = [
        {
            "id": 1,
            "tc_code": "TC-01",
            "title": "Verify promo coupon validation and expiry",
            "description": "Validate promo discount coupon codes and show error for expired coupons",
            "steps": "1. Enter coupon SAVE20; 2. Enter expired coupon",
            "expected_result": "Valid coupon applies discount; expired code displays error",
        },
        {
            "id": 2,
            "tc_code": "TC-02",
            "title": "Verify valid and expired coupon codes",
            "description": "Validate discount promo codes and show error for expired coupon",
            "steps": "1. Enter SAVE20; 2. Enter expired coupon",
            "expected_result": "Valid coupon applies discount; expired code displays error",
        },
        {
            "id": 3,
            "tc_code": "TC-03",
            "title": "Verify PDF invoice export",
            "description": "Customer downloads tax invoice PDF from order details",
            "steps": "1. Open order; 2. Click Download PDF",
            "expected_result": "PDF downloads with tax lines",
        },
    ]

    dups = detect_duplicate_tests(test_cases, threshold=0.65)
    assert len(dups) == 1
    assert {dups[0]["tc_a_code"], dups[0]["tc_b_code"]} == {"TC-01", "TC-02"}
    assert dups[0]["similarity_score"] >= 0.70


def test_near_identical_scripts_flagged():
    from analyzer.duplicate_detector import detect_duplicate_tests

    tcs = [
        {"id": 1, "tc_code": "TC-1", "title": "Verify password reset email sent", "description": "Submit forgot password form and confirm email link", "steps": "Enter email, submit", "expected_result": "Reset email received", "is_archived": 0},
        {"id": 2, "tc_code": "TC-2", "title": "Verify forgot password email link", "description": "Submit forgot password form and verify email link received", "steps": "Enter email, submit", "expected_result": "Reset link email received", "is_archived": 0},
    ]
    dups = detect_duplicate_tests(tcs, threshold=0.55)
    assert len(dups) == 1


def test_archived_tests_excluded_from_dups():
    from analyzer.duplicate_detector import detect_duplicate_tests

    tcs = [
        {"id": 1, "tc_code": "TC-1", "title": "Verify login", "description": "Submit form", "steps": "Click", "expected_result": "Pass", "is_archived": 1},
        {"id": 2, "tc_code": "TC-2", "title": "Verify login", "description": "Submit form", "steps": "Click", "expected_result": "Pass", "is_archived": 0},
    ]
    assert detect_duplicate_tests(tcs, threshold=0.50) == []

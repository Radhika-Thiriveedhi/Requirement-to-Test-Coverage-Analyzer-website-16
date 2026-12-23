"""Project lifecycle, selection, and demo seeding services."""

from __future__ import annotations

import sqlite3
from typing import Any

from analyzer.analysis_engine import AnalysisEngine
from analyzer.requirement_normalizer import normalize_requirement_text
from models.analysis_model import AnalysisModel
from models.mapping_model import MappingModel
from models.project_model import ProjectModel
from models.requirement_model import RequirementModel
from models.test_case_model import TestCaseModel
from utils.validators import normalize_code, normalize_project_status


def list_projects(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Return all projects ordered by latest activity."""
    return ProjectModel.list_all(conn)


def resolve_active_project(
    conn: sqlite3.Connection,
    requested_project_id: int | None = None,
    session_project_id: int | None = None,
) -> dict[str, Any] | None:
    """Resolve the currently selected project, falling back gracefully to the latest project."""
    for candidate_id in (requested_project_id, session_project_id):
        if candidate_id:
            project = ProjectModel.get_by_id(conn, int(candidate_id))
            if project:
                return project
    return ProjectModel.get_first(conn)


def create_project(
    conn: sqlite3.Connection,
    code: str,
    name: str,
    version: str = "v1.0",
    owner: str = "QA Engineering",
    description: str = "",
    status: str = "Active",
) -> int:
    """Create a new TestMap project with validated code and status."""
    cleaned_code = normalize_code(code, "PRJ", 1)
    if ProjectModel.get_by_code(conn, cleaned_code):
        raise ValueError(f"Project code '{cleaned_code}' already exists.")
    return ProjectModel.create(
        conn,
        code=cleaned_code,
        name=name,
        version=version,
        owner=owner,
        description=description,
        status=normalize_project_status(status),
    )


def update_project(
    conn: sqlite3.Connection,
    project_id: int,
    name: str,
    version: str,
    owner: str,
    description: str,
    status: str,
) -> None:
    """Update project metadata."""
    ProjectModel.update(
        conn,
        project_id=project_id,
        name=name,
        version=version,
        owner=owner,
        description=description,
        status=normalize_project_status(status),
    )


def delete_project(conn: sqlite3.Connection, project_id: int) -> None:
    """Delete a project and all cascaded records."""
    ProjectModel.delete(conn, project_id)


def load_auth_example_project(conn: sqlite3.Connection, code: str = "AUTH-01") -> int:
    """Create or refresh the classic 5-requirement / 4-test-case (80% coverage) sample project."""
    existing = ProjectModel.get_by_code(conn, code)
    if existing:
        return int(existing["id"])

    pid = ProjectModel.create(
        conn,
        code=code,
        name="Customer Auth & Profile Portal",
        version="v1.0",
        owner="Aarav Nair (QA Lead)",
        description="Core user identity lifecycle covering registration, login, password reset, profile updates, and session logout.",
        status="Active",
    )

    reqs = [
        ("REQ-01", "User registration", "User should be able to register", "Authentication & Access", "Critical"),
        ("REQ-02", "User login", "User should be able to log in", "Authentication & Access", "Critical"),
        ("REQ-03", "Password reset", "User should be able to reset password", "Authentication & Access", "High"),
        ("REQ-04", "Profile update", "User should be able to update profile", "Account Management", "Medium"),
        ("REQ-05", "User logout", "User should be able to log out", "Authentication & Access", "High"),
    ]
    req_ids: dict[str, int] = {}
    for req_code, title, desc, cat, prio in reqs:
        rid, _ = RequirementModel.upsert(
            conn, pid, req_code, title, desc, cat, prio,
            source_file="sample_requirements.csv",
            normalized_text=normalize_requirement_text(title, desc),
        )
        req_ids[req_code] = rid

    tcs = [
        ("TC-01", "Verify user registration", "Verify new user registration with valid email and password", "1. Open signup page\n2. Fill valid details\n3. Submit", "Account created and confirmation shown", "Authentication", "Passed"),
        ("TC-02", "Verify login with valid credentials", "Verify login with valid credentials and active account", "1. Open login form\n2. Enter valid email and password\n3. Submit", "User enters dashboard with active session", "Authentication", "Passed"),
        ("TC-03", "Verify password reset", "Verify password reset workflow via recovery link", "1. Click forgot password\n2. Enter registered email\n3. Set new password", "Password updated and old password invalidated", "Authentication", "Passed"),
        ("TC-04", "Verify profile update", "Verify user profile update saves display name and phone", "1. Open account settings\n2. Edit display name\n3. Save changes", "Updated profile persists across reload", "Account Management", "Not Run"),
    ]
    tc_ids: dict[str, int] = {}
    for tc_code, title, desc, steps, expected, module, status in tcs:
        tc_ids[tc_code] = TestCaseModel.upsert(
            conn, pid, tc_code, title, desc, steps, expected, module, status,
            source_file="sample_test_cases.csv",
        )

    # Confirm the 4 verified mappings (leaving REQ-05 uncovered -> 80% coverage, 4 of 5)
    for r_code, t_code, score, reason in (
        ("REQ-01", "TC-01", 0.91, "Confirmed registration test coverage"),
        ("REQ-02", "TC-02", 0.89, "Confirmed valid-credential login coverage"),
        ("REQ-03", "TC-03", 0.93, "Confirmed password reset flow coverage"),
        ("REQ-04", "TC-04", 0.90, "Confirmed profile update coverage"),
    ):
        MappingModel.upsert_mapping(
            conn,
            project_id=pid,
            requirement_id=req_ids[r_code],
            test_case_id=tc_ids[t_code],
            mapping_type="confirmed",
            source="manual",
            similarity_score=score,
            match_reason=reason,
            preserve_manual_decision=False,
        )

    # Baseline v0.9 snapshot for instant version comparison
    AnalysisModel.save_snapshot(
        conn,
        project_id=pid,
        snapshot_label="v0.9 Initial Sprint",
        project_version="v0.9",
        metrics={
            "total_requirements": 5,
            "covered_requirements": 2,
            "uncovered_requirements": 3,
            "suggested_only_requirements": 1,
            "needs_review_requirements": 0,
            "total_test_cases": 3,
            "duplicate_count": 0,
            "coverage_percentage": 40.0,
            "potential_coverage_percentage": 60.0,
            "execution_pass_rate": 66.7,
            "execution_progress_rate": 66.7,
            "snapshot_details": {
                "req_statuses": {
                    "REQ-01": "covered",
                    "REQ-02": "covered",
                    "REQ-03": "suggested",
                    "REQ-04": "uncovered",
                    "REQ-05": "uncovered",
                }
            },
        },
    )

    AnalysisEngine.run_full_analysis(
        conn, pid, save_snapshot=True, snapshot_label="v1.0 Release Audit"
    )
    return pid


def load_shopflow_demo_project(conn: sqlite3.Connection, code: str = "SHOP-02") -> int:
    """Create a rich multi-module project showcasing suggestions, duplicates, impact review, and execution stats."""
    existing = ProjectModel.get_by_code(conn, code)
    if existing:
        return int(existing["id"])

    pid = ProjectModel.create(
        conn,
        code=code,
        name="ShopFlow Checkout & Billing",
        version="v2.1",
        owner="Meera Krishnan (Release QA)",
        description="End-to-end e-commerce checkout, promo codes, payment authorization, refund processing, and PDF invoice export.",
        status="In Review",
    )

    reqs = [
        ("REQ-101", "Cart item quantity update", "User should be able to update item quantities and recalculate cart totals", "Cart & Catalog", "High"),
        ("REQ-102", "Promo coupon validation", "System must validate discount promo codes and reject expired coupons", "Cart & Catalog", "Medium"),
        ("REQ-103", "Card payment authorization", "Checkout must authorize credit card payments securely over tokenization", "Payments & Billing", "Critical"),
        ("REQ-104", "Failed payment retry", "User should be able to retry a declined payment without losing cart items", "Payments & Billing", "Critical"),
        ("REQ-105", "Two-factor checkout guard", "High-value orders above threshold must require OTP verification before capture", "Security & Compliance", "Critical"),
        ("REQ-106", "Order confirmation email", "System shall send an order confirmation email immediately after successful purchase", "Notifications", "Medium"),
        ("REQ-107", "Partial refund issuance", "Finance admin should be able to issue partial refunds to the original payment method", "Payments & Billing", "High"),
        ("REQ-108", "PDF invoice download", "Customer should be able to download a tax-compliant PDF invoice from order history", "Reporting & Export", "Medium"),
        ("REQ-109", "Address book management", "User should be able to save and set a default shipping address", "User Profile", "Low"),
        ("REQ-110", "Rate limit checkout attempts", "System must throttle repeated failed payment attempts to prevent card testing abuse", "Security & Compliance", "Critical"),
    ]
    req_ids: dict[str, int] = {}
    for req_code, title, desc, cat, prio in reqs:
        rid, _ = RequirementModel.upsert(
            conn, pid, req_code, title, desc, cat, prio,
            source_file="shopflow_prd_v2.1.docx",
            normalized_text=normalize_requirement_text(title, desc),
        )
        req_ids[req_code] = rid

    tcs = [
        ("TC-101", "Verify cart quantity recalculation", "Verify updating item quantity recalculates subtotal and tax accurately", "1. Add 2 items\n2. Change qty to 4\n3. Inspect subtotal", "Subtotal updates immediately to 4x unit price", "Cart & Catalog", "Passed"),
        ("TC-102", "Verify valid and expired coupon codes", "Verify discount code applies percentage off and rejects expired promo coupon", "1. Apply SAVE20\n2. Apply EXPIRED10", "Valid code discounts total; expired code shows error", "Cart & Catalog", "Passed"),
        ("TC-103", "Verify tokenized credit card payment", "Verify card payment authorization succeeds via payment gateway token", "1. Enter test card\n2. Submit checkout payment", "Transaction authorized and order ID issued", "Payments & Billing", "Passed"),
        ("TC-104", "Verify retry after declined card", "Verify user can retry failed payment with a secondary card while preserving cart", "1. Submit declined card\n2. Enter valid card and retry", "Cart items remain intact and retry succeeds", "Payments & Billing", "Failed"),
        ("TC-105", "Verify OTP challenge on high-value order", "Verify two-factor OTP prompt triggers for high-value checkout orders", "1. Build cart > $500\n2. Proceed to pay\n3. Enter OTP", "OTP challenge required before payment capture", "Security & Compliance", "Blocked"),
        ("TC-106", "Verify order confirmation email dispatch", "Verify confirmation email sends upon completed checkout order", "1. Complete purchase\n2. Check mail queue", "Confirmation email delivered within 30s", "Notifications", "Passed"),
        ("TC-107", "Verify partial refund to original card", "Verify finance admin issues partial refund against captured payment", "1. Open settled order\n2. Refund $25 partial amount", "Refund recorded and balance updated", "Payments & Billing", "Passed"),
        ("TC-108", "Verify PDF invoice export from order history", "Verify customer can download PDF invoice from order details page", "1. Open past order\n2. Click Download PDF Invoice", "Valid PDF invoice downloads with tax breakdown", "Reporting & Export", "Not Run"),
        ("TC-109", "Verify promo coupon validation and expiry", "Validate promo discount coupon codes and show error for expired coupons", "1. Enter coupon SAVE20\n2. Enter expired coupon", "Valid coupon applies discount; expired code displays error", "Cart & Catalog", "Not Run"),
        ("TC-110", "Verify tokenization of credit card checkout", "Test credit card payment authorization during checkout using gateway token", "1. Submit tokenized card in checkout", "Payment authorized cleanly", "Payments & Billing", "Passed"),
    ]
    tc_ids: dict[str, int] = {}
    for tc_code, title, desc, steps, expected, module, status in tcs:
        tc_ids[tc_code] = TestCaseModel.upsert(
            conn, pid, tc_code, title, desc, steps, expected, module, status,
            source_file="shopflow_regression_suite.xlsx",
        )

    # Confirm core mappings; leave REQ-108 as auto-suggested, REQ-109 & REQ-110 uncovered, and REQ-105 flagged for change-impact review
    for r_code, t_code, score in (
        ("REQ-101", "TC-101", 0.92),
        ("REQ-102", "TC-102", 0.91),
        ("REQ-103", "TC-103", 0.90),
        ("REQ-104", "TC-104", 0.89),
        ("REQ-106", "TC-106", 0.92),
        ("REQ-107", "TC-107", 0.94),
    ):
        MappingModel.upsert_mapping(
            conn, pid, req_ids[r_code], tc_ids[t_code],
            mapping_type="confirmed", source="manual",
            similarity_score=score, match_reason="Verified QA traceability link",
            preserve_manual_decision=False,
        )

    # Simulate Requirement Change Impact on REQ-105
    MappingModel.upsert_mapping(
        conn, pid, req_ids["REQ-105"], tc_ids["TC-105"],
        mapping_type="needs_review", source="manual",
        similarity_score=0.88,
        match_reason="Matched concepts: order, otp, checkout",
        reviewer_note="Threshold lowered from $1000 to $500 in v2.1; re-verify test data",
        preserve_manual_decision=False,
    )
    conn.execute(
        "UPDATE requirements SET version = 2, impact_flag = 1, change_note = ? WHERE id = ?",
        ("Threshold lowered to $500 in v2.1 PRD", req_ids["REQ-105"]),
    )
    conn.commit()

    AnalysisModel.save_snapshot(
        conn,
        project_id=pid,
        snapshot_label="v2.0 Pre-Holiday Baseline",
        project_version="v2.0",
        metrics={
            "total_requirements": 9,
            "covered_requirements": 5,
            "uncovered_requirements": 4,
            "suggested_only_requirements": 2,
            "needs_review_requirements": 0,
            "total_test_cases": 8,
            "duplicate_count": 1,
            "coverage_percentage": 55.6,
            "potential_coverage_percentage": 77.8,
            "execution_pass_rate": 75.0,
            "execution_progress_rate": 75.0,
            "snapshot_details": {
                "req_statuses": {
                    "REQ-101": "covered",
                    "REQ-102": "covered",
                    "REQ-103": "covered",
                    "REQ-104": "suggested",
                    "REQ-105": "covered",
                    "REQ-106": "covered",
                    "REQ-107": "suggested",
                    "REQ-108": "uncovered",
                    "REQ-109": "uncovered",
                }
            },
        },
    )

    AnalysisEngine.run_full_analysis(
        conn, pid, save_snapshot=True, snapshot_label="v2.1 Release Candidate"
    )
    return pid


def seed_demo_if_empty(conn: sqlite3.Connection) -> None:
    """Seed both showcase projects on first startup when no projects exist yet."""
    if ProjectModel.list_all(conn):
        return
    load_auth_example_project(conn)
    load_shopflow_demo_project(conn)

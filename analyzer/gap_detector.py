"""Identifies and prioritizes uncovered and unconfirmed requirement gaps."""

from __future__ import annotations

from typing import Any

PRIORITY_WEIGHTS = {
    "Critical": 100,
    "High": 75,
    "Medium": 50,
    "Low": 25,
}

SENSITIVE_KEYWORDS = (
    "security", "auth", "login", "logout", "password", "encrypt",
    "payment", "billing", "refund", "checkout", "privacy", "permission",
    "role", "admin", "delete", "lockout", "audit",
)


def _gap_risk_score(req: dict[str, Any]) -> int:
    score = PRIORITY_WEIGHTS.get(req.get("priority", "Medium"), 50)
    text = f"{req.get('title', '')} {req.get('description', '')} {req.get('category', '')}".lower()
    if any(k in text for k in SENSITIVE_KEYWORDS):
        score += 15
    if req.get("coverage_status") == "uncovered" and req.get("suggested_count", 0) == 0:
        score += 15
    elif req.get("coverage_status") == "needs_review":
        score += 10
    return score


def detect_coverage_gaps(analyzed_requirements: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return unconfirmed/uncovered requirements ranked by business & security criticality."""
    gaps: list[dict[str, Any]] = []
    for req in analyzed_requirements:
        status = req.get("coverage_status", "uncovered")
        if status == "covered":
            continue

        risk_score = _gap_risk_score(req)
        if status == "needs_review":
            action = "Re-verify linked test cases after requirement modification"
        elif status == "suggested":
            action = "Review and confirm pending test case suggestion(s)"
        else:
            action = "Author new test case or manually link existing coverage"

        gaps.append(
            {
                **req,
                "gap_score": risk_score,
                "gap_tier": (
                    "Severe" if risk_score >= 100
                    else "High" if risk_score >= 75
                    else "Moderate"
                ),
                "recommended_action": action,
            }
        )

    gaps.sort(
        key=lambda item: (
            -item["gap_score"],
            0 if item["coverage_status"] == "uncovered" else 1,
            item["req_code"],
        )
    )
    return gaps

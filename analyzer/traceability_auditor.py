"""Bidirectional requirement-to-test traceability completeness auditor."""

from __future__ import annotations

from typing import Any


def compute_orphan_test_ratio(test_cases: list[dict[str, Any]], orphan_tests: list[dict[str, Any]]) -> dict[str, Any]:
    """Calculate fraction of test cases lacking any linked requirement mapping."""
    total = len(test_cases)
    orphans = len(orphan_tests)
    pct = round((orphans / total) * 100.0, 1) if total > 0 else 0.0
    return {"total_test_cases": total, "orphan_count": orphans, "orphan_pct": pct}


def audit_traceability_health(summary: dict[str, Any]) -> dict[str, Any]:
    """Evaluate mapping confirmation, orphan ratio, and change-impact review flags."""
    orphan_info = compute_orphan_test_ratio(summary.get("test_cases", []), summary.get("orphan_test_cases", []))
    impacted = sum(1 for r in summary.get("analyzed_requirements", []) if r.get("coverage_status") == "needs_review")
    return {
        "confirmed_coverage_pct": float(summary.get("metrics", {}).get("coverage_percentage", 0.0)),
        "orphan_metrics": orphan_info,
        "needs_review_count": impacted,
        "healthy": impacted == 0 and orphan_info["orphan_count"] == 0,
    }

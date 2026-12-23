"""Calculates overall, category-wise, and priority-wise coverage statistics."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def calculate_coverage_metrics(analyzed_requirements: list[dict[str, Any]]) -> dict[str, Any]:
    """Calculate confirmed coverage %, potential coverage %, and category/priority breakdowns."""
    total = len(analyzed_requirements)
    covered = sum(1 for r in analyzed_requirements if r["coverage_status"] == "covered")
    needs_review = sum(1 for r in analyzed_requirements if r["coverage_status"] == "needs_review")
    suggested_only = sum(1 for r in analyzed_requirements if r["coverage_status"] == "suggested")
    uncovered = sum(1 for r in analyzed_requirements if r["coverage_status"] == "uncovered")

    confirmed_pct = round((covered / total) * 100.0, 1) if total else 0.0
    potential_covered = covered + needs_review + suggested_only
    potential_pct = round((potential_covered / total) * 100.0, 1) if total else 0.0

    # Category-wise breakdown
    cat_buckets: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "covered": 0, "needs_review": 0, "suggested": 0, "uncovered": 0}
    )
    prio_buckets: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "covered": 0, "uncovered": 0}
    )

    for req in analyzed_requirements:
        cat = req.get("category") or "Functional"
        prio = req.get("priority") or "Medium"
        status = req["coverage_status"]

        cat_buckets[cat]["total"] += 1
        cat_buckets[cat][status] += 1

        prio_buckets[prio]["total"] += 1
        if status == "covered":
            prio_buckets[prio]["covered"] += 1
        else:
            prio_buckets[prio]["uncovered"] += 1

    by_category = []
    for cat_name in sorted(cat_buckets.keys()):
        b = cat_buckets[cat_name]
        pct = round((b["covered"] / b["total"]) * 100.0, 1) if b["total"] else 0.0
        by_category.append({"category": cat_name, **b, "coverage_pct": pct})

    by_priority = []
    for prio_name in ("Critical", "High", "Medium", "Low"):
        b = prio_buckets.get(prio_name, {"total": 0, "covered": 0, "uncovered": 0})
        pct = round((b["covered"] / b["total"]) * 100.0, 1) if b["total"] else 0.0
        by_priority.append({"priority": prio_name, **b, "coverage_pct": pct})

    return {
        "total_requirements": total,
        "covered_requirements": covered,
        "needs_review_requirements": needs_review,
        "suggested_only_requirements": suggested_only,
        "uncovered_requirements": total - covered,
        "strictly_unmapped_requirements": uncovered,
        "coverage_percentage": confirmed_pct,
        "potential_coverage_percentage": potential_pct,
        "by_category": by_category,
        "by_priority": by_priority,
    }

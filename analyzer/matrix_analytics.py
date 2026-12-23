"""Requirement risk weighting, gap density, and coverage matrix analytics."""

from __future__ import annotations

from typing import Any

PRIORITY_WEIGHTS = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}


def compute_weighted_coverage_score(analyzed_requirements: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute business-priority-weighted confirmed coverage score (0-100)."""
    total_weight = 0
    covered_weight = 0
    for req in analyzed_requirements:
        w = PRIORITY_WEIGHTS.get(str(req.get("priority", "Medium")), 2)
        total_weight += w
        if req.get("coverage_status") == "covered":
            covered_weight += w
    score = round((covered_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
    return {"total_weight": total_weight, "covered_weight": covered_weight, "weighted_coverage_pct": score}


def compute_uncovered_risk_density(analyzed_requirements: list[dict[str, Any]]) -> dict[str, Any]:
    """Measure uncovered plus change-impact requirements share and alert band."""
    total = len(analyzed_requirements)
    exposed = sum(1 for r in analyzed_requirements if r.get("coverage_status") in ("uncovered", "needs_review"))
    ratio = round((exposed / total) * 100.0, 1) if total > 0 else 0.0
    band = "Clear" if exposed == 0 else ("Critical" if ratio >= 50.0 else ("Elevated" if ratio >= 20.0 else "Watch"))
    return {"total_requirements": total, "exposed_requirements": exposed, "exposure_pct": ratio, "band": band}


def rank_uncovered_categories(by_category: list[dict[str, Any]], limit: int = 5) -> list[dict[str, Any]]:
    """Order requirement categories by uncovered count and lowest coverage_pct."""
    ordered = sorted(
        by_category,
        key=lambda c: (-int(c.get("uncovered", 0)), float(c.get("coverage_pct", 0.0)), str(c.get("category", ""))),
    )
    return [
        {
            "category": str(c.get("category", "")),
            "total": int(c.get("total", 0)),
            "uncovered": int(c.get("uncovered", 0)),
            "coverage_pct": float(c.get("coverage_pct", 0.0)),
        }
        for c in ordered[: max(1, int(limit))]
    ]


def calculate_change_impact_ratio(analyzed_requirements: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute share of requirements flagged as needs_review after spec edits."""
    total = len(analyzed_requirements)
    impacted = sum(1 for r in analyzed_requirements if r.get("coverage_status") == "needs_review")
    pct = round((impacted / total) * 100.0, 1) if total > 0 else 0.0
    return {"needs_review_count": impacted, "impact_pct": pct}

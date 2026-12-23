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


def summarize_project_coverage_analytics(summary: dict[str, Any]) -> dict[str, Any]:
    """Build priority-weighted coverage and gap risk summary for one project."""
    reqs = summary.get("analyzed_requirements", [])
    by_cat = summary.get("metrics", {}).get("by_category", [])
    return {
        "project_code": summary.get("project", {}).get("code", ""),
        "weighted_coverage": compute_weighted_coverage_score(reqs),
        "risk_density": compute_uncovered_risk_density(reqs),
        "change_impact": calculate_change_impact_ratio(reqs),
        "category_gaps": rank_uncovered_categories(by_cat, limit=5),
    }


def summarize_workspace_coverage_posture(project_summaries: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate weighted coverage rates across multiple workspace projects."""
    if not project_summaries:
        return {"project_count": 0, "avg_weighted_pct": 0.0, "total_exposed": 0}
    weighted_scores = [
        float(summarize_project_coverage_analytics(s)["weighted_coverage"]["weighted_coverage_pct"])
        for s in project_summaries
    ]
    exposed = sum(
        int(summarize_project_coverage_analytics(s)["risk_density"]["exposed_requirements"])
        for s in project_summaries
    )
    return {
        "project_count": len(project_summaries),
        "avg_weighted_pct": round(sum(weighted_scores) / len(project_summaries), 1),
        "total_exposed": exposed,
    }


def count_pending_suggestions(mappings: list[dict[str, Any]]) -> int:
    """Count candidate traceability links awaiting manual confirmation."""
    return sum(1 for m in mappings if m.get("mapping_type") == "suggested")

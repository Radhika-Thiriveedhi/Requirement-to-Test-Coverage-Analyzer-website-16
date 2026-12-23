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

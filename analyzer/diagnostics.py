"""Matcher threshold telemetry and coverage distribution diagnostics."""

from __future__ import annotations

from typing import Any


def summarize_engine_configuration(config_obj) -> dict[str, Any]:
    """Return active matching and duplicate thresholds for traceability diagnostics."""
    return {
        "suggestion_threshold": float(config_obj.get("MATCH_SUGGESTION_THRESHOLD", 0.28)),
        "high_confidence_threshold": float(config_obj.get("MATCH_HIGH_CONFIDENCE_THRESHOLD", 0.62)),
        "duplicate_threshold": float(config_obj.get("DUPLICATE_THRESHOLD", 0.60)),
    }


def summarize_gap_severity_mix(gaps: list[dict[str, Any]]) -> dict[str, int]:
    """Group coverage gap items by business priority level."""
    counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for gap in gaps:
        prio = str(gap.get("priority", "Medium"))
        counts[prio] = counts.get(prio, 0) + 1
    return counts

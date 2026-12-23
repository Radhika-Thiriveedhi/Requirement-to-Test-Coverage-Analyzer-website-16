"""Input validation and normalization guards for TestMap forms and APIs."""

from __future__ import annotations

import re

VALID_PRIORITIES = ("Critical", "High", "Medium", "Low")
VALID_EXECUTION_STATUSES = ("Passed", "Failed", "Blocked", "Not Run")
VALID_MAPPING_TYPES = ("suggested", "confirmed", "rejected", "needs_review")
VALID_PROJECT_STATUSES = ("Active", "In Review", "Released", "Archived")


def normalize_code(raw: str, prefix: str, fallback_index: int = 1) -> str:
    """Sanitize an identifier like REQ-01 or TC-04 into uppercase alphanumeric/hyphen."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", (raw or "").strip()).strip("-").upper()
    if not cleaned:
        return f"{prefix}-{fallback_index:02d}"
    return cleaned[:32]


def normalize_priority(raw: str | None) -> str:
    """Normalize a priority string into one of Critical/High/Medium/Low."""
    val = (raw or "").strip().lower()
    mapping = {
        "critical": "Critical",
        "p0": "Critical",
        "blocker": "Critical",
        "sev1": "Critical",
        "high": "High",
        "p1": "High",
        "sev2": "High",
        "medium": "Medium",
        "med": "Medium",
        "normal": "Medium",
        "p2": "Medium",
        "low": "Low",
        "minor": "Low",
        "p3": "Low",
    }
    return mapping.get(val, "Medium")


def normalize_execution_status(raw: str | None) -> str:
    """Normalize test execution status strings."""
    val = (raw or "").strip().lower().replace("_", " ").replace("-", " ")
    mapping = {
        "passed": "Passed",
        "pass": "Passed",
        "ok": "Passed",
        "success": "Passed",
        "failed": "Failed",
        "fail": "Failed",
        "error": "Failed",
        "blocked": "Blocked",
        "block": "Blocked",
        "skipped": "Blocked",
        "not run": "Not Run",
        "notrun": "Not Run",
        "pending": "Not Run",
        "untested": "Not Run",
        "todo": "Not Run",
        "": "Not Run",
    }
    return mapping.get(val, "Not Run")


def normalize_project_status(raw: str | None) -> str:
    """Normalize project lifecycle status."""
    val = (raw or "").strip()
    for candidate in VALID_PROJECT_STATUSES:
        if candidate.lower() == val.lower():
            return candidate
    return "Active"


def validate_required_text(value: str | None, field_name: str, min_len: int = 2) -> tuple[bool, str]:
    """Validate non-empty text fields and return (ok, error_message)."""
    cleaned = (value or "").strip()
    if len(cleaned) < min_len:
        return False, f"{field_name} must be at least {min_len} characters long."
    return True, ""


def sanitize_csv_cell(value: object) -> str:
    """Escape leading spreadsheet formula characters to prevent CSV formula injection."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text

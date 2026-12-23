"""Cleans, standardizes, and enriches requirement text for accurate matching."""

from __future__ import annotations

from typing import Any

from utils.text_processor import clean_whitespace, tokenize
from utils.validators import normalize_priority


def normalize_requirement_text(title: str, description: str) -> str:
    """Produce a standardized space-separated token string representing requirement intent."""
    combined = clean_whitespace(f"{title} {description}")
    tokens = tokenize(combined)
    # Preserve unique order while retaining duplicates from title emphasis
    return " ".join(tokens)


def normalize_requirement_record(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a single requirement payload before storage or matching."""
    title = clean_whitespace(str(raw.get("title", "")))
    description = clean_whitespace(str(raw.get("description", ""))) or title
    if not title:
        title = description[:72]
    category = clean_whitespace(str(raw.get("category", ""))) or "Functional"
    priority = normalize_priority(str(raw.get("priority", "Medium")))
    normalized_text = normalize_requirement_text(title, description)

    return {
        "req_code": str(raw.get("req_code", "")).strip().upper(),
        "title": title,
        "description": description,
        "category": category,
        "priority": priority,
        "source_file": str(raw.get("source_file", "")).strip(),
        "normalized_text": normalized_text,
    }


def normalize_requirements_batch(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize a list of requirement dicts."""
    return [normalize_requirement_record(item) for item in items]

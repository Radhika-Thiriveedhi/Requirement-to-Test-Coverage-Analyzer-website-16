"""Requirement CRUD, import, and change-impact services."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from analyzer.analysis_engine import AnalysisEngine
from analyzer.requirement_extractor import extract_requirements_from_file
from analyzer.requirement_normalizer import (
    normalize_requirement_text,
    normalize_requirements_batch,
)
from models.mapping_model import MappingModel
from models.project_model import ProjectModel
from models.requirement_model import RequirementModel
from utils.validators import normalize_code, normalize_priority


def list_requirements_with_coverage(
    conn: sqlite3.Connection,
    project_id: int,
    category: str = "",
    priority: str = "",
    coverage_filter: str = "",
    search: str = "",
) -> list[dict[str, Any]]:
    """Return requirements enriched with live coverage status and linked test counts."""
    summary = AnalysisEngine.build_project_summary(conn, project_id)
    items = summary["analyzed_requirements"]

    if category:
        items = [r for r in items if r["category"].lower() == category.strip().lower()]
    if priority:
        items = [r for r in items if r["priority"].lower() == priority.strip().lower()]
    if coverage_filter:
        items = [r for r in items if r["coverage_status"] == coverage_filter.strip().lower()]
    if search:
        q = search.strip().lower()
        items = [
            r
            for r in items
            if q in r["req_code"].lower()
            or q in r["title"].lower()
            or q in r["description"].lower()
            or q in r["category"].lower()
        ]
    return items


def create_requirement(
    conn: sqlite3.Connection,
    project_id: int,
    req_code: str,
    title: str,
    description: str,
    category: str = "Functional",
    priority: str = "Medium",
    run_analysis: bool = True,
) -> int:
    """Create a manual requirement and optionally refresh smart suggestions."""
    code = normalize_code(req_code, "REQ", 1) if req_code.strip() else RequirementModel.next_code(conn, project_id)
    if RequirementModel.get_by_code(conn, project_id, code):
        raise ValueError(f"Requirement ID '{code}' already exists in this project.")
    norm = normalize_requirement_text(title, description)
    req_id, _ = RequirementModel.upsert(
        conn,
        project_id=project_id,
        req_code=code,
        title=title,
        description=description,
        category=category or "Functional",
        priority=normalize_priority(priority),
        source_file="Manual entry",
        normalized_text=norm,
    )
    ProjectModel.touch(conn, project_id)
    if run_analysis:
        AnalysisEngine.run_full_analysis(conn, project_id, save_snapshot=False)
    return req_id


def update_requirement(
    conn: sqlite3.Connection,
    req_id: int,
    req_code: str,
    title: str,
    description: str,
    category: str,
    priority: str,
    change_note: str = "",
) -> int:
    """Update a requirement and flag confirmed mappings for review when its text changes."""
    existing = RequirementModel.get_by_id(conn, req_id)
    if not existing:
        raise ValueError(f"Requirement {req_id} not found.")

    text_changed = (
        existing["title"].strip() != title.strip()
        or existing["description"].strip() != description.strip()
    )
    cleaned_code = normalize_code(req_code, "REQ", 1)
    norm = normalize_requirement_text(title, description)

    RequirementModel.update_by_id(
        conn,
        req_id=req_id,
        req_code=cleaned_code,
        title=title,
        description=description,
        category=category,
        priority=normalize_priority(priority),
        normalized_text=norm,
        change_note=change_note or ("Modified requirement specification" if text_changed else existing["change_note"]),
        bump_version=text_changed,
        set_impact=text_changed,
    )

    impacted_count = 0
    if text_changed:
        impacted_count = MappingModel.mark_requirement_mappings_for_review(conn, req_id)

    AnalysisEngine.run_full_analysis(conn, int(existing["project_id"]), save_snapshot=False)
    return impacted_count


def resolve_requirement_impact(conn: sqlite3.Connection, req_id: int) -> None:
    """Confirm all needs_review mappings on a requirement and clear its impact flag."""
    req = RequirementModel.get_by_id(conn, req_id)
    if not req:
        return
    mappings = MappingModel.list_by_project(conn, int(req["project_id"]))
    for m in mappings:
        if int(m["requirement_id"]) == req_id and m["mapping_type"] == "needs_review":
            MappingModel.update_status(conn, int(m["id"]), "confirmed", "Re-verified after requirement update")
    RequirementModel.clear_impact_flag(conn, req_id)
    ProjectModel.touch(conn, int(req["project_id"]))


def delete_requirement(conn: sqlite3.Connection, req_id: int) -> int | None:
    """Delete a requirement and return its project_id."""
    existing = RequirementModel.get_by_id(conn, req_id)
    if not existing:
        return None
    project_id = int(existing["project_id"])
    RequirementModel.delete(conn, req_id)
    ProjectModel.touch(conn, project_id)
    return project_id


def import_requirements_from_file(
    conn: sqlite3.Connection,
    project_id: int,
    file_path: str | Path,
) -> dict[str, int]:
    """Extract, normalize, and store requirements from an uploaded document/spreadsheet."""
    raw_items = extract_requirements_from_file(file_path)
    normalized_items = normalize_requirements_batch(raw_items)

    imported = 0
    updated = 0
    impacted = 0

    for item in normalized_items:
        existing = RequirementModel.get_by_code(conn, project_id, item["req_code"])
        req_id, changed_existing = RequirementModel.upsert(
            conn,
            project_id=project_id,
            req_code=item["req_code"],
            title=item["title"],
            description=item["description"],
            category=item["category"],
            priority=item["priority"],
            source_file=item["source_file"],
            normalized_text=item["normalized_text"],
        )
        if existing:
            updated += 1
            if changed_existing:
                impacted += MappingModel.mark_requirement_mappings_for_review(conn, req_id)
        else:
            imported += 1

    if normalized_items:
        AnalysisEngine.run_full_analysis(conn, project_id, save_snapshot=False)

    return {
        "extracted": len(normalized_items),
        "imported": imported,
        "updated": updated,
        "impacted_mappings": impacted,
    }

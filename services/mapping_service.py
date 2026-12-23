"""Traceability mapping management services (confirm, reject, manual link, matrix view)."""

from __future__ import annotations

import sqlite3
from typing import Any

from models.mapping_model import MappingModel
from models.project_model import ProjectModel
from models.requirement_model import RequirementModel
from models.test_case_model import TestCaseModel


def confirm_mapping(conn: sqlite3.Connection, mapping_id: int, note: str = "") -> dict[str, Any] | None:
    """Confirm a suggested or needs_review mapping and clear requirement impact if resolved."""
    mapping = MappingModel.get_by_id(conn, mapping_id)
    if not mapping:
        return None
    MappingModel.update_status(
        conn, mapping_id, "confirmed", note or "Confirmed by QA reviewer"
    )
    req_id = int(mapping["requirement_id"])
    # Clear requirement impact flag if no remaining needs_review mappings exist for this requirement
    siblings = [
        m
        for m in MappingModel.list_by_project(conn, int(mapping["project_id"]))
        if int(m["requirement_id"]) == req_id and m["mapping_type"] == "needs_review"
    ]
    if not siblings:
        RequirementModel.clear_impact_flag(conn, req_id)
    ProjectModel.touch(conn, int(mapping["project_id"]))
    return MappingModel.get_by_id(conn, mapping_id)


def reject_mapping(conn: sqlite3.Connection, mapping_id: int, note: str = "") -> dict[str, Any] | None:
    """Mark a mapping suggestion as rejected so auto-analysis won't suggest it again."""
    mapping = MappingModel.get_by_id(conn, mapping_id)
    if not mapping:
        return None
    MappingModel.update_status(
        conn, mapping_id, "rejected", note or "Rejected by QA reviewer"
    )
    ProjectModel.touch(conn, int(mapping["project_id"]))
    return MappingModel.get_by_id(conn, mapping_id)


def create_or_confirm_pair(
    conn: sqlite3.Connection,
    project_id: int,
    requirement_id: int,
    test_case_id: int,
    mapping_type: str = "confirmed",
    note: str = "",
) -> int:
    """Manually link a requirement and test case (many-to-many) as confirmed coverage."""
    req = RequirementModel.get_by_id(conn, requirement_id)
    tc = TestCaseModel.get_by_id(conn, test_case_id)
    if not req or not tc or int(req["project_id"]) != project_id or int(tc["project_id"]) != project_id:
        raise ValueError("Invalid requirement or test case selection for this project.")

    mapping_id = MappingModel.upsert_mapping(
        conn,
        project_id=project_id,
        requirement_id=requirement_id,
        test_case_id=test_case_id,
        mapping_type=mapping_type,
        source="manual",
        similarity_score=1.0 if mapping_type == "confirmed" else 0.0,
        match_reason="Manual traceability assignment",
        reviewer_note=note or "Manually mapped",
        preserve_manual_decision=False,
    )
    if mapping_type == "confirmed":
        RequirementModel.clear_impact_flag(conn, requirement_id)
    ProjectModel.touch(conn, project_id)
    return mapping_id


def confirm_high_confidence_suggestions(
    conn: sqlite3.Connection,
    project_id: int,
    min_score: float = 0.62,
) -> int:
    """Confirm all auto-suggested mappings meeting or exceeding min_score."""
    mappings = MappingModel.list_by_project(conn, project_id)
    count = 0
    for m in mappings:
        if m["mapping_type"] == "suggested" and float(m["similarity_score"]) >= min_score:
            MappingModel.update_status(
                conn,
                int(m["id"]),
                "confirmed",
                f"Batch confirmed (>= {int(min_score * 100)}% match score)",
            )
            count += 1
    if count:
        ProjectModel.touch(conn, project_id)
    return count


def delete_mapping(conn: sqlite3.Connection, mapping_id: int) -> int | None:
    """Remove a mapping completely."""
    existing = MappingModel.get_by_id(conn, mapping_id)
    if not existing:
        return None
    project_id = int(existing["project_id"])
    MappingModel.delete(conn, mapping_id)
    ProjectModel.touch(conn, project_id)
    return project_id


def build_matrix_grid(
    analyzed_requirements: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    mappings: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build fast lookup structure for the many-to-many traceability matrix grid."""
    cell_map: dict[str, dict[str, Any]] = {}
    for m in mappings:
        key = f"{m['requirement_id']}:{m['test_case_id']}"
        cell_map[key] = m

    return {
        "requirements": analyzed_requirements,
        "test_cases": test_cases,
        "cell_map": cell_map,
    }


def summarize_mapping_distribution(mappings: list[dict]) -> dict[str, int]:
    """Summarize counts across confirmed, suggested, needs_review, and rejected mappings."""
    counts = {"confirmed": 0, "suggested": 0, "needs_review": 0, "rejected": 0}
    for m in mappings:
        kind = str(m.get("mapping_type", "suggested"))
        if kind in counts:
            counts[kind] += 1
    return counts

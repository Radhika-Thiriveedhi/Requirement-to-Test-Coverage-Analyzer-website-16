"""Test case CRUD, file import, and execution progress services."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from analyzer.analysis_engine import AnalysisEngine
from analyzer.test_case_parser import parse_test_cases_from_file
from models.mapping_model import MappingModel
from models.project_model import ProjectModel
from models.requirement_model import RequirementModel
from models.test_case_model import TestCaseModel
from utils.validators import normalize_code, normalize_execution_status


def list_test_cases_with_links(
    conn: sqlite3.Connection,
    project_id: int,
    module: str = "",
    execution_status: str = "",
    search: str = "",
) -> list[dict[str, Any]]:
    """Return active test cases annotated with linked requirement codes."""
    tcs = TestCaseModel.list_by_project(
        conn, project_id, module=module, execution_status=execution_status, search=search
    )
    mappings = MappingModel.list_by_project(conn, project_id)
    links_by_tc: dict[int, list[dict[str, Any]]] = {}
    for m in mappings:
        if m["mapping_type"] in ("confirmed", "needs_review", "suggested"):
            links_by_tc.setdefault(int(m["test_case_id"]), []).append(m)

    enriched = []
    for tc in tcs:
        attached = links_by_tc.get(int(tc["id"]), [])
        enriched.append(
            {
                **tc,
                "linked_mappings": attached,
                "confirmed_links": [m for m in attached if m["mapping_type"] == "confirmed"],
                "suggested_links": [m for m in attached if m["mapping_type"] == "suggested"],
            }
        )
    return enriched


def create_test_case(
    conn: sqlite3.Connection,
    project_id: int,
    tc_code: str,
    title: str,
    description: str = "",
    steps: str = "",
    expected_result: str = "",
    module: str = "General",
    execution_status: str = "Not Run",
    linked_requirement_ids: list[int] | None = None,
    run_analysis: bool = True,
) -> int:
    """Create a test case, optionally confirm mappings to requirements, and run analysis."""
    code = normalize_code(tc_code, "TC", 1) if tc_code.strip() else TestCaseModel.next_code(conn, project_id)
    if TestCaseModel.get_by_code(conn, project_id, code):
        raise ValueError(f"Test Case ID '{code}' already exists in this project.")

    tc_id = TestCaseModel.upsert(
        conn,
        project_id=project_id,
        tc_code=code,
        title=title,
        description=description or title,
        steps=steps,
        expected_result=expected_result,
        module=module or "General",
        execution_status=normalize_execution_status(execution_status),
        source_file="Manual entry",
    )

    if linked_requirement_ids:
        for req_id in linked_requirement_ids:
            MappingModel.upsert_mapping(
                conn,
                project_id=project_id,
                requirement_id=int(req_id),
                test_case_id=tc_id,
                mapping_type="confirmed",
                source="manual",
                similarity_score=1.0,
                match_reason="Linked manually during test case creation",
                preserve_manual_decision=False,
            )

    ProjectModel.touch(conn, project_id)
    if run_analysis:
        AnalysisEngine.run_full_analysis(conn, project_id, save_snapshot=False)
    return tc_id


def update_test_case(
    conn: sqlite3.Connection,
    tc_id: int,
    tc_code: str,
    title: str,
    description: str,
    steps: str,
    expected_result: str,
    module: str,
    execution_status: str,
    execution_notes: str = "",
) -> None:
    """Update a test case and refresh duplicate/matching diagnostics."""
    existing = TestCaseModel.get_by_id(conn, tc_id)
    if not existing:
        raise ValueError(f"Test case {tc_id} not found.")
    TestCaseModel.update_by_id(
        conn,
        tc_id=tc_id,
        tc_code=normalize_code(tc_code, "TC", 1),
        title=title,
        description=description,
        steps=steps,
        expected_result=expected_result,
        module=module,
        execution_status=normalize_execution_status(execution_status),
        execution_notes=execution_notes,
    )
    AnalysisEngine.run_full_analysis(conn, int(existing["project_id"]), save_snapshot=False)


def update_execution_status(
    conn: sqlite3.Connection,
    tc_id: int,
    execution_status: str,
    execution_notes: str | None = None,
) -> dict[str, Any] | None:
    """Update execution status (Passed/Failed/Blocked/Not Run) on a single test case."""
    tc = TestCaseModel.get_by_id(conn, tc_id)
    if not tc:
        return None
    normalized = normalize_execution_status(execution_status)
    TestCaseModel.update_execution_status(conn, tc_id, normalized, execution_notes)
    ProjectModel.touch(conn, int(tc["project_id"]))
    return TestCaseModel.get_by_id(conn, tc_id)


def delete_or_archive_test_case(
    conn: sqlite3.Connection, tc_id: int, archive_only: bool = False
) -> int | None:
    """Archive or permanently delete a test case and return its project_id."""
    existing = TestCaseModel.get_by_id(conn, tc_id)
    if not existing:
        return None
    project_id = int(existing["project_id"])
    if archive_only:
        TestCaseModel.archive(conn, tc_id)
    else:
        TestCaseModel.delete(conn, tc_id)
    AnalysisEngine.run_full_analysis(conn, project_id, save_snapshot=False)
    return project_id


def import_test_cases_from_file(
    conn: sqlite3.Connection,
    project_id: int,
    file_path: str | Path,
) -> dict[str, int]:
    """Parse and import test cases from CSV, Excel, Word, PDF, or TXT files."""
    parsed = parse_test_cases_from_file(file_path)
    imported = 0
    updated = 0

    for item in parsed:
        existing = TestCaseModel.get_by_code(conn, project_id, item["tc_code"])
        tc_id = TestCaseModel.upsert(
            conn,
            project_id=project_id,
            tc_code=item["tc_code"],
            title=item["title"],
            description=item["description"],
            steps=item["steps"],
            expected_result=item["expected_result"],
            module=item["module"],
            execution_status=item["execution_status"],
            source_file=item["source_file"],
        )
        if existing:
            updated += 1
        else:
            imported += 1

        # If the test file explicitly cites REQ codes, suggest them with high confidence (never auto-confirm)
        for req_code in item.get("explicit_req_codes", []):
            req = RequirementModel.get_by_code(conn, project_id, req_code)
            if req:
                MappingModel.upsert_mapping(
                    conn,
                    project_id=project_id,
                    requirement_id=int(req["id"]),
                    test_case_id=tc_id,
                    mapping_type="suggested",
                    source="imported",
                    similarity_score=0.92,
                    match_reason=f"Explicit {req_code} citation in imported test case",
                    matched_terms=req_code.lower(),
                    preserve_manual_decision=True,
                )

    if parsed:
        AnalysisEngine.run_full_analysis(conn, project_id, save_snapshot=False)

    return {"parsed": len(parsed), "imported": imported, "updated": updated}

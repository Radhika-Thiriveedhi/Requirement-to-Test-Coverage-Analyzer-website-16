"""SQLite repository for requirement-to-test-case mappings."""

from __future__ import annotations

import sqlite3
from typing import Any

from database.db import utc_now


class MappingModel:
    """CRUD operations for many-to-many requirement-to-test-case traceability mappings."""

    @staticmethod
    def list_by_project(conn: sqlite3.Connection, project_id: int) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT m.*,
                   r.req_code, r.title AS req_title, r.category AS req_category,
                   r.priority AS req_priority, r.impact_flag AS req_impact_flag,
                   tc.tc_code, tc.title AS tc_title, tc.execution_status,
                   tc.module AS tc_module, tc.is_archived
            FROM mappings m
            JOIN requirements r ON r.id = m.requirement_id
            JOIN test_cases tc ON tc.id = m.test_case_id
            WHERE m.project_id = ? AND tc.is_archived = 0
            ORDER BY r.req_code ASC, m.similarity_score DESC, tc.tc_code ASC
            """,
            (project_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, mapping_id: int) -> dict[str, Any] | None:
        row = conn.execute("SELECT * FROM mappings WHERE id = ?", (mapping_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_pair(
        conn: sqlite3.Connection, requirement_id: int, test_case_id: int
    ) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT * FROM mappings WHERE requirement_id = ? AND test_case_id = ?",
            (requirement_id, test_case_id),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def upsert_mapping(
        conn: sqlite3.Connection,
        project_id: int,
        requirement_id: int,
        test_case_id: int,
        mapping_type: str = "suggested",
        source: str = "auto",
        similarity_score: float = 0.0,
        match_reason: str = "",
        matched_terms: str = "",
        reviewer_note: str = "",
        preserve_manual_decision: bool = True,
    ) -> int:
        """Create or update a mapping while preserving user confirm/reject choices when requested."""
        existing = MappingModel.get_pair(conn, requirement_id, test_case_id)
        now = utc_now()
        if existing:
            if preserve_manual_decision and existing["mapping_type"] in (
                "confirmed",
                "rejected",
                "needs_review",
            ):
                conn.execute(
                    """
                    UPDATE mappings
                    SET similarity_score = ?, match_reason = ?, matched_terms = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        max(float(existing["similarity_score"]), float(similarity_score)),
                        match_reason or existing["match_reason"],
                        matched_terms or existing["matched_terms"],
                        now,
                        existing["id"],
                    ),
                )
                conn.commit()
                return int(existing["id"])

            conn.execute(
                """
                UPDATE mappings
                SET mapping_type = ?, source = ?, similarity_score = ?, match_reason = ?,
                    matched_terms = ?, reviewer_note = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    mapping_type,
                    source,
                    float(similarity_score),
                    match_reason,
                    matched_terms,
                    reviewer_note or existing["reviewer_note"],
                    now,
                    existing["id"],
                ),
            )
            conn.commit()
            return int(existing["id"])

        cur = conn.execute(
            """
            INSERT INTO mappings (
                project_id, requirement_id, test_case_id, mapping_type, source,
                similarity_score, match_reason, matched_terms, reviewer_note,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                requirement_id,
                test_case_id,
                mapping_type,
                source,
                float(similarity_score),
                match_reason,
                matched_terms,
                reviewer_note,
                now,
                now,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def update_status(
        conn: sqlite3.Connection,
        mapping_id: int,
        mapping_type: str,
        reviewer_note: str = "",
    ) -> None:
        conn.execute(
            """
            UPDATE mappings
            SET mapping_type = ?, reviewer_note = ?, updated_at = ?
            WHERE id = ?
            """,
            (mapping_type, reviewer_note.strip(), utc_now(), mapping_id),
        )
        conn.commit()

    @staticmethod
    def mark_requirement_mappings_for_review(
        conn: sqlite3.Connection, requirement_id: int
    ) -> int:
        """Flag confirmed mappings of a modified requirement as needs_review."""
        now = utc_now()
        cur = conn.execute(
            """
            UPDATE mappings
            SET mapping_type = 'needs_review',
                reviewer_note = 'Requirement text modified; re-verify test alignment',
                updated_at = ?
            WHERE requirement_id = ? AND mapping_type = 'confirmed'
            """,
            (now, requirement_id),
        )
        conn.commit()
        return cur.rowcount

    @staticmethod
    def delete_stale_suggestions(conn: sqlite3.Connection, project_id: int) -> None:
        """Remove unconfirmed auto-suggestions before re-running the matcher."""
        conn.execute(
            "DELETE FROM mappings WHERE project_id = ? AND mapping_type = 'suggested' AND source = 'auto'",
            (project_id,),
        )
        conn.commit()

    @staticmethod
    def delete(conn: sqlite3.Connection, mapping_id: int) -> None:
        conn.execute("DELETE FROM mappings WHERE id = ?", (mapping_id,))
        conn.commit()

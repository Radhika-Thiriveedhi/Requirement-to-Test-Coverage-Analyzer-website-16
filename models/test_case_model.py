"""SQLite repository for test cases."""

from __future__ import annotations

import sqlite3
from typing import Any

from database.db import utc_now


class TestCaseModel:
    """CRUD and execution tracking operations for test cases."""

    @staticmethod
    def list_by_project(
        conn: sqlite3.Connection,
        project_id: int,
        module: str = "",
        execution_status: str = "",
        search: str = "",
        include_archived: bool = False,
    ) -> list[dict[str, Any]]:
        query = "SELECT * FROM test_cases WHERE project_id = ?"
        params: list[Any] = [project_id]
        if not include_archived:
            query += " AND is_archived = 0"
        if module:
            query += " AND LOWER(module) = LOWER(?)"
            params.append(module.strip())
        if execution_status:
            query += " AND LOWER(execution_status) = LOWER(?)"
            params.append(execution_status.strip())
        if search:
            like = f"%{search.strip()}%"
            query += " AND (tc_code LIKE ? OR title LIKE ? OR description LIKE ? OR steps LIKE ?)"
            params.extend([like, like, like, like])
        query += " ORDER BY tc_code ASC, id ASC"
        return [dict(r) for r in conn.execute(query, params).fetchall()]

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, tc_id: int) -> dict[str, Any] | None:
        row = conn.execute("SELECT * FROM test_cases WHERE id = ?", (tc_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_code(
        conn: sqlite3.Connection, project_id: int, tc_code: str
    ) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT * FROM test_cases WHERE project_id = ? AND tc_code = ?",
            (project_id, tc_code.upper()),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def next_code(conn: sqlite3.Connection, project_id: int, prefix: str = "TC") -> str:
        rows = conn.execute(
            "SELECT tc_code FROM test_cases WHERE project_id = ?", (project_id,)
        ).fetchall()
        max_num = 0
        for row in rows:
            parts = row["tc_code"].split("-")
            if parts and parts[-1].isdigit():
                max_num = max(max_num, int(parts[-1]))
        return f"{prefix}-{max_num + 1:02d}"

    @staticmethod
    def upsert(
        conn: sqlite3.Connection,
        project_id: int,
        tc_code: str,
        title: str,
        description: str = "",
        steps: str = "",
        expected_result: str = "",
        module: str = "General",
        execution_status: str = "Not Run",
        source_file: str = "",
    ) -> int:
        existing = TestCaseModel.get_by_code(conn, project_id, tc_code)
        now = utc_now()
        executed_at = now if execution_status in ("Passed", "Failed", "Blocked") else ""
        if existing:
            conn.execute(
                """
                UPDATE test_cases
                SET title = ?, description = ?, steps = ?, expected_result = ?,
                    module = ?, execution_status = ?, executed_at = ?,
                    source_file = ?, is_archived = 0, updated_at = ?
                WHERE id = ?
                """,
                (
                    title.strip(),
                    description.strip(),
                    steps.strip(),
                    expected_result.strip(),
                    module.strip() or "General",
                    execution_status,
                    executed_at or existing["executed_at"],
                    source_file or existing["source_file"],
                    now,
                    existing["id"],
                ),
            )
            conn.commit()
            return int(existing["id"])

        cur = conn.execute(
            """
            INSERT INTO test_cases (
                project_id, tc_code, title, description, steps, expected_result,
                module, execution_status, executed_at, execution_notes, source_file,
                is_archived, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, 0, ?, ?)
            """,
            (
                project_id,
                tc_code.upper(),
                title.strip(),
                description.strip(),
                steps.strip(),
                expected_result.strip(),
                module.strip() or "General",
                execution_status,
                executed_at,
                source_file,
                now,
                now,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def update_by_id(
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
        now = utc_now()
        executed_at = now if execution_status in ("Passed", "Failed", "Blocked") else ""
        conn.execute(
            """
            UPDATE test_cases
            SET tc_code = ?, title = ?, description = ?, steps = ?, expected_result = ?,
                module = ?, execution_status = ?, executed_at = ?, execution_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                tc_code.upper(),
                title.strip(),
                description.strip(),
                steps.strip(),
                expected_result.strip(),
                module.strip() or "General",
                execution_status,
                executed_at,
                execution_notes.strip(),
                now,
                tc_id,
            ),
        )
        conn.commit()

    @staticmethod
    def update_execution_status(
        conn: sqlite3.Connection,
        tc_id: int,
        execution_status: str,
        execution_notes: str | None = None,
    ) -> None:
        now = utc_now()
        executed_at = now if execution_status in ("Passed", "Failed", "Blocked") else ""
        if execution_notes is None:
            conn.execute(
                """
                UPDATE test_cases
                SET execution_status = ?, executed_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (execution_status, executed_at, now, tc_id),
            )
        else:
            conn.execute(
                """
                UPDATE test_cases
                SET execution_status = ?, executed_at = ?, execution_notes = ?, updated_at = ?
                WHERE id = ?
                """,
                (execution_status, executed_at, execution_notes.strip(), now, tc_id),
            )
        conn.commit()

    @staticmethod
    def archive(conn: sqlite3.Connection, tc_id: int) -> None:
        conn.execute(
            "UPDATE test_cases SET is_archived = 1, updated_at = ? WHERE id = ?",
            (utc_now(), tc_id),
        )
        conn.commit()

    @staticmethod
    def delete(conn: sqlite3.Connection, tc_id: int) -> None:
        conn.execute("DELETE FROM test_cases WHERE id = ?", (tc_id,))
        conn.commit()

    @staticmethod
    def modules_for_project(conn: sqlite3.Connection, project_id: int) -> list[str]:
        rows = conn.execute(
            "SELECT DISTINCT module FROM test_cases WHERE project_id = ? AND is_archived = 0 ORDER BY module ASC",
            (project_id,),
        ).fetchall()
        return [r["module"] for r in rows]

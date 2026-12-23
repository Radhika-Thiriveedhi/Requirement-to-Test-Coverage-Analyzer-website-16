"""SQLite repository for projects."""

from __future__ import annotations

import sqlite3
from typing import Any

from database.db import utc_now


class ProjectModel:
    """CRUD operations for TestMap projects."""

    @staticmethod
    def list_all(conn: sqlite3.Connection) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT p.*,
                (SELECT COUNT(*) FROM requirements r WHERE r.project_id = p.id) AS requirement_count,
                (SELECT COUNT(*) FROM test_cases tc WHERE tc.project_id = p.id AND tc.is_archived = 0) AS test_case_count,
                (SELECT coverage_percentage FROM analysis_snapshots s
                 WHERE s.project_id = p.id ORDER BY s.id DESC LIMIT 1) AS latest_coverage
            FROM projects p
            ORDER BY p.updated_at DESC, p.id DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, project_id: int) -> dict[str, Any] | None:
        row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_code(conn: sqlite3.Connection, code: str) -> dict[str, Any] | None:
        row = conn.execute("SELECT * FROM projects WHERE code = ?", (code.upper(),)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_first(conn: sqlite3.Connection) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT * FROM projects ORDER BY updated_at DESC, id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def create(
        conn: sqlite3.Connection,
        code: str,
        name: str,
        version: str = "v1.0",
        owner: str = "QA Engineering",
        description: str = "",
        status: str = "Active",
    ) -> int:
        now = utc_now()
        cur = conn.execute(
            """
            INSERT INTO projects (code, name, version, owner, description, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code.upper(), name.strip(), version.strip() or "v1.0", owner.strip() or "QA Engineering", description.strip(), status, now, now),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def update(
        conn: sqlite3.Connection,
        project_id: int,
        name: str,
        version: str,
        owner: str,
        description: str,
        status: str,
    ) -> None:
        now = utc_now()
        conn.execute(
            """
            UPDATE projects
            SET name = ?, version = ?, owner = ?, description = ?, status = ?, updated_at = ?
            WHERE id = ?
            """,
            (name.strip(), version.strip() or "v1.0", owner.strip() or "QA Engineering", description.strip(), status, now, project_id),
        )
        conn.commit()

    @staticmethod
    def touch(conn: sqlite3.Connection, project_id: int) -> None:
        conn.execute(
            "UPDATE projects SET updated_at = ? WHERE id = ?",
            (utc_now(), project_id),
        )
        conn.commit()

    @staticmethod
    def delete(conn: sqlite3.Connection, project_id: int) -> None:
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()

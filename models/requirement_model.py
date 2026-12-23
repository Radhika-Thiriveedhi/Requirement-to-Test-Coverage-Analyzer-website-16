"""SQLite repository for software requirements."""

from __future__ import annotations

import sqlite3
from typing import Any

from database.db import utc_now


class RequirementModel:
    """CRUD and query operations for requirements."""

    @staticmethod
    def list_by_project(
        conn: sqlite3.Connection,
        project_id: int,
        category: str = "",
        priority: str = "",
        search: str = "",
    ) -> list[dict[str, Any]]:
        query = "SELECT * FROM requirements WHERE project_id = ?"
        params: list[Any] = [project_id]
        if category:
            query += " AND LOWER(category) = LOWER(?)"
            params.append(category.strip())
        if priority:
            query += " AND LOWER(priority) = LOWER(?)"
            params.append(priority.strip())
        if search:
            like = f"%{search.strip()}%"
            query += " AND (req_code LIKE ? OR title LIKE ? OR description LIKE ? OR category LIKE ?)"
            params.extend([like, like, like, like])
        query += " ORDER BY req_code ASC, id ASC"
        return [dict(r) for r in conn.execute(query, params).fetchall()]

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, req_id: int) -> dict[str, Any] | None:
        row = conn.execute("SELECT * FROM requirements WHERE id = ?", (req_id,)).fetchone()
        return dict(row) if row else None

    @staticmethod
    def get_by_code(
        conn: sqlite3.Connection, project_id: int, req_code: str
    ) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT * FROM requirements WHERE project_id = ? AND req_code = ?",
            (project_id, req_code.upper()),
        ).fetchone()
        return dict(row) if row else None

    @staticmethod
    def next_code(conn: sqlite3.Connection, project_id: int, prefix: str = "REQ") -> str:
        rows = conn.execute(
            "SELECT req_code FROM requirements WHERE project_id = ?", (project_id,)
        ).fetchall()
        max_num = 0
        for row in rows:
            parts = row["req_code"].split("-")
            if parts and parts[-1].isdigit():
                max_num = max(max_num, int(parts[-1]))
        return f"{prefix}-{max_num + 1:02d}"

    @staticmethod
    def upsert(
        conn: sqlite3.Connection,
        project_id: int,
        req_code: str,
        title: str,
        description: str,
        category: str = "Functional",
        priority: str = "Medium",
        source_file: str = "",
        normalized_text: str = "",
    ) -> tuple[int, bool]:
        """Insert or update requirement by (project_id, req_code). Returns (id, changed_existing)."""
        existing = RequirementModel.get_by_code(conn, project_id, req_code)
        now = utc_now()
        if existing:
            text_changed = (
                existing["description"].strip() != description.strip()
                or existing["title"].strip() != title.strip()
            )
            new_version = existing["version"] + (1 if text_changed else 0)
            impact = 1 if text_changed else existing["impact_flag"]
            change_note = "Updated via upload/import" if text_changed else existing["change_note"]
            conn.execute(
                """
                UPDATE requirements
                SET title = ?, description = ?, category = ?, priority = ?,
                    source_file = ?, version = ?, impact_flag = ?, change_note = ?,
                    normalized_text = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    title.strip(),
                    description.strip(),
                    category.strip() or "Functional",
                    priority,
                    source_file or existing["source_file"],
                    new_version,
                    impact,
                    change_note,
                    normalized_text,
                    now,
                    existing["id"],
                ),
            )
            conn.commit()
            return int(existing["id"]), text_changed

        cur = conn.execute(
            """
            INSERT INTO requirements (
                project_id, req_code, title, description, category, priority,
                source_file, version, impact_flag, change_note, normalized_text,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 1, 0, '', ?, ?, ?)
            """,
            (
                project_id,
                req_code.upper(),
                title.strip(),
                description.strip(),
                category.strip() or "Functional",
                priority,
                source_file,
                normalized_text,
                now,
                now,
            ),
        )
        conn.commit()
        return int(cur.lastrowid), False

    @staticmethod
    def update_by_id(
        conn: sqlite3.Connection,
        req_id: int,
        req_code: str,
        title: str,
        description: str,
        category: str,
        priority: str,
        normalized_text: str,
        change_note: str = "",
        bump_version: bool = False,
        set_impact: bool = False,
    ) -> None:
        existing = RequirementModel.get_by_id(conn, req_id)
        if not existing:
            return
        now = utc_now()
        new_version = existing["version"] + (1 if bump_version else 0)
        new_impact = 1 if set_impact else existing["impact_flag"]
        conn.execute(
            """
            UPDATE requirements
            SET req_code = ?, title = ?, description = ?, category = ?, priority = ?,
                normalized_text = ?, version = ?, impact_flag = ?, change_note = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                req_code.upper(),
                title.strip(),
                description.strip(),
                category.strip() or "Functional",
                priority,
                normalized_text,
                new_version,
                new_impact,
                change_note.strip(),
                now,
                req_id,
            ),
        )
        conn.commit()

    @staticmethod
    def clear_impact_flag(conn: sqlite3.Connection, req_id: int) -> None:
        conn.execute(
            "UPDATE requirements SET impact_flag = 0, updated_at = ? WHERE id = ?",
            (utc_now(), req_id),
        )
        conn.commit()

    @staticmethod
    def delete(conn: sqlite3.Connection, req_id: int) -> None:
        conn.execute("DELETE FROM requirements WHERE id = ?", (req_id,))
        conn.commit()

    @staticmethod
    def categories_for_project(conn: sqlite3.Connection, project_id: int) -> list[str]:
        rows = conn.execute(
            "SELECT DISTINCT category FROM requirements WHERE project_id = ? ORDER BY category ASC",
            (project_id,),
        ).fetchall()
        return [r["category"] for r in rows]

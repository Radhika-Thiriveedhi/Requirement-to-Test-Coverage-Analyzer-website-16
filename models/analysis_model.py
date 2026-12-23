"""SQLite repository for analysis snapshots, duplicate pairs, and generated reports."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import utc_now


class AnalysisModel:
    """Persistence for analysis snapshots, detected duplicate pairs, and exported reports."""

    @staticmethod
    def save_snapshot(
        conn: sqlite3.Connection,
        project_id: int,
        snapshot_label: str,
        project_version: str,
        metrics: dict[str, Any],
    ) -> int:
        now = utc_now()
        cur = conn.execute(
            """
            INSERT INTO analysis_snapshots (
                project_id, snapshot_label, project_version,
                total_requirements, covered_requirements, uncovered_requirements,
                suggested_only_requirements, needs_review_requirements,
                total_test_cases, duplicate_count,
                coverage_percentage, potential_coverage_percentage,
                execution_pass_rate, execution_progress_rate,
                summary_json, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                snapshot_label.strip() or f"Snapshot {project_version}",
                project_version,
                int(metrics.get("total_requirements", 0)),
                int(metrics.get("covered_requirements", 0)),
                int(metrics.get("uncovered_requirements", 0)),
                int(metrics.get("suggested_only_requirements", 0)),
                int(metrics.get("needs_review_requirements", 0)),
                int(metrics.get("total_test_cases", 0)),
                int(metrics.get("duplicate_count", 0)),
                float(metrics.get("coverage_percentage", 0.0)),
                float(metrics.get("potential_coverage_percentage", 0.0)),
                float(metrics.get("execution_pass_rate", 0.0)),
                float(metrics.get("execution_progress_rate", 0.0)),
                json.dumps(metrics.get("snapshot_details", {})),
                now,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_snapshots(conn: sqlite3.Connection, project_id: int | None = None) -> list[dict[str, Any]]:
        if project_id is not None:
            rows = conn.execute(
                """
                SELECT s.*, p.name AS project_name, p.code AS project_code
                FROM analysis_snapshots s
                JOIN projects p ON p.id = s.project_id
                WHERE s.project_id = ?
                ORDER BY s.id DESC
                """,
                (project_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT s.*, p.name AS project_name, p.code AS project_code
                FROM analysis_snapshots s
                JOIN projects p ON p.id = s.project_id
                ORDER BY s.id DESC
                """
            ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            try:
                item["details"] = json.loads(item.get("summary_json") or "{}")
            except json.JSONDecodeError:
                item["details"] = {}
            results.append(item)
        return results

    @staticmethod
    def get_snapshot(conn: sqlite3.Connection, snapshot_id: int) -> dict[str, Any] | None:
        row = conn.execute(
            """
            SELECT s.*, p.name AS project_name, p.code AS project_code
            FROM analysis_snapshots s
            JOIN projects p ON p.id = s.project_id
            WHERE s.id = ?
            """,
            (snapshot_id,),
        ).fetchone()
        if not row:
            return None
        item = dict(row)
        try:
            item["details"] = json.loads(item.get("summary_json") or "{}")
        except json.JSONDecodeError:
            item["details"] = {}
        return item

    @staticmethod
    def sync_duplicates(
        conn: sqlite3.Connection,
        project_id: int,
        pairs: list[dict[str, Any]],
    ) -> None:
        """Replace open duplicate records while preserving previously dismissed pairs."""
        existing = conn.execute(
            "SELECT test_case_a_id, test_case_b_id, status FROM duplicate_pairs WHERE project_id = ?",
            (project_id,),
        ).fetchall()
        status_map = {
            (min(r["test_case_a_id"], r["test_case_b_id"]), max(r["test_case_a_id"], r["test_case_b_id"])): r["status"]
            for r in existing
        }
        conn.execute("DELETE FROM duplicate_pairs WHERE project_id = ?", (project_id,))
        now = utc_now()
        for pair in pairs:
            a_id = min(int(pair["test_case_a_id"]), int(pair["test_case_b_id"]))
            b_id = max(int(pair["test_case_a_id"]), int(pair["test_case_b_id"]))
            prev_status = status_map.get((a_id, b_id), "open")
            conn.execute(
                """
                INSERT INTO duplicate_pairs (
                    project_id, test_case_a_id, test_case_b_id, similarity_score,
                    duplicate_level, shared_terms, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    a_id,
                    b_id,
                    float(pair["similarity_score"]),
                    pair["duplicate_level"],
                    pair.get("shared_terms", ""),
                    prev_status,
                    now,
                ),
            )
        conn.commit()

    @staticmethod
    def list_duplicates(conn: sqlite3.Connection, project_id: int) -> list[dict[str, Any]]:
        rows = conn.execute(
            """
            SELECT d.*,
                   a.tc_code AS tc_a_code, a.title AS tc_a_title, a.description AS tc_a_desc,
                   a.steps AS tc_a_steps, a.expected_result AS tc_a_expected, a.module AS tc_a_module,
                   b.tc_code AS tc_b_code, b.title AS tc_b_title, b.description AS tc_b_desc,
                   b.steps AS tc_b_steps, b.expected_result AS tc_b_expected, b.module AS tc_b_module
            FROM duplicate_pairs d
            JOIN test_cases a ON a.id = d.test_case_a_id
            JOIN test_cases b ON b.id = d.test_case_b_id
            WHERE d.project_id = ? AND a.is_archived = 0 AND b.is_archived = 0
            ORDER BY d.status ASC, d.similarity_score DESC
            """,
            (project_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def update_duplicate_status(conn: sqlite3.Connection, dup_id: int, status: str) -> None:
        conn.execute("UPDATE duplicate_pairs SET status = ? WHERE id = ?", (status, dup_id))
        conn.commit()

    @staticmethod
    def log_report(
        conn: sqlite3.Connection,
        project_id: int,
        report_type: str,
        filename: str,
        file_size: int,
    ) -> int:
        cur = conn.execute(
            """
            INSERT INTO generated_reports (project_id, report_type, filename, file_size, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (project_id, report_type, filename, int(file_size), utc_now()),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_reports(
        conn: sqlite3.Connection, project_id: int | None = None
    ) -> list[dict[str, Any]]:
        if project_id is not None:
            rows = conn.execute(
                """
                SELECT r.*, p.name AS project_name, p.code AS project_code
                FROM generated_reports r
                JOIN projects p ON p.id = r.project_id
                WHERE r.project_id = ?
                ORDER BY r.id DESC
                """,
                (project_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT r.*, p.name AS project_name, p.code AS project_code
                FROM generated_reports r
                JOIN projects p ON p.id = r.project_id
                ORDER BY r.id DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def get_report(conn: sqlite3.Connection, report_id: int) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT * FROM generated_reports WHERE id = ?", (report_id,)
        ).fetchone()
        return dict(row) if row else None

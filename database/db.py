"""SQLite database initialization and connection helpers for TestMap."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import current_app, g


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    version TEXT NOT NULL DEFAULT 'v1.0',
    owner TEXT NOT NULL DEFAULT 'QA Engineering',
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Active',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    req_code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Functional',
    priority TEXT NOT NULL DEFAULT 'Medium',
    source_file TEXT NOT NULL DEFAULT '',
    version INTEGER NOT NULL DEFAULT 1,
    impact_flag INTEGER NOT NULL DEFAULT 0,
    change_note TEXT NOT NULL DEFAULT '',
    normalized_text TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    UNIQUE (project_id, req_code)
);

CREATE TABLE IF NOT EXISTS test_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    tc_code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    steps TEXT NOT NULL DEFAULT '',
    expected_result TEXT NOT NULL DEFAULT '',
    module TEXT NOT NULL DEFAULT 'General',
    execution_status TEXT NOT NULL DEFAULT 'Not Run',
    executed_at TEXT NOT NULL DEFAULT '',
    execution_notes TEXT NOT NULL DEFAULT '',
    source_file TEXT NOT NULL DEFAULT '',
    is_archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    UNIQUE (project_id, tc_code)
);

CREATE TABLE IF NOT EXISTS mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    requirement_id INTEGER NOT NULL,
    test_case_id INTEGER NOT NULL,
    mapping_type TEXT NOT NULL DEFAULT 'suggested',
    source TEXT NOT NULL DEFAULT 'auto',
    similarity_score REAL NOT NULL DEFAULT 0.0,
    match_reason TEXT NOT NULL DEFAULT '',
    matched_terms TEXT NOT NULL DEFAULT '',
    reviewer_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (requirement_id) REFERENCES requirements(id) ON DELETE CASCADE,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    UNIQUE (requirement_id, test_case_id)
);

CREATE TABLE IF NOT EXISTS duplicate_pairs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    test_case_a_id INTEGER NOT NULL,
    test_case_b_id INTEGER NOT NULL,
    similarity_score REAL NOT NULL,
    duplicate_level TEXT NOT NULL,
    shared_terms TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (test_case_a_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (test_case_b_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    UNIQUE (project_id, test_case_a_id, test_case_b_id)
);

CREATE TABLE IF NOT EXISTS analysis_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    snapshot_label TEXT NOT NULL,
    project_version TEXT NOT NULL DEFAULT 'v1.0',
    total_requirements INTEGER NOT NULL DEFAULT 0,
    covered_requirements INTEGER NOT NULL DEFAULT 0,
    uncovered_requirements INTEGER NOT NULL DEFAULT 0,
    suggested_only_requirements INTEGER NOT NULL DEFAULT 0,
    needs_review_requirements INTEGER NOT NULL DEFAULT 0,
    total_test_cases INTEGER NOT NULL DEFAULT 0,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    coverage_percentage REAL NOT NULL DEFAULT 0.0,
    potential_coverage_percentage REAL NOT NULL DEFAULT 0.0,
    execution_pass_rate REAL NOT NULL DEFAULT 0.0,
    execution_progress_rate REAL NOT NULL DEFAULT 0.0,
    summary_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS generated_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    report_type TEXT NOT NULL,
    filename TEXT NOT NULL,
    file_size INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_req_project ON requirements(project_id);
CREATE INDEX IF NOT EXISTS idx_tc_project ON test_cases(project_id);
CREATE INDEX IF NOT EXISTS idx_map_project ON mappings(project_id);
CREATE INDEX IF NOT EXISTS idx_map_req ON mappings(requirement_id);
CREATE INDEX IF NOT EXISTS idx_map_tc ON mappings(test_case_id);
CREATE INDEX IF NOT EXISTS idx_dup_project ON duplicate_pairs(project_id);
CREATE INDEX IF NOT EXISTS idx_snap_project ON analysis_snapshots(project_id);
CREATE INDEX IF NOT EXISTS idx_rep_project ON generated_reports(project_id);
"""


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp truncated to seconds."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection configured with Row access and foreign keys."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> sqlite3.Connection:
    """Return the request-scoped SQLite connection for the active Flask app."""
    if "db" not in g:
        g.db = get_connection(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exception: BaseException | None = None) -> None:
    """Close the request-scoped SQLite connection if open."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db_path: str | Path) -> None:
    """Initialize all TestMap tables and indexes at db_path."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()

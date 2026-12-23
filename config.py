"""Application configuration for TestMap Requirement-to-Test Coverage Analyzer."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Base configuration used across local development and production runs."""

    APP_NAME = "TestMap"
    APP_TAGLINE = "Requirement-to-Test Coverage & Traceability Workbench"
    SECRET_KEY = os.environ.get("TESTMAP_SECRET_KEY", "testmap-local-workbench-secret-2026")

    INSTANCE_DIR = BASE_DIR / "instance"
    UPLOAD_FOLDER = BASE_DIR / "uploads"
    REPORTS_FOLDER = BASE_DIR / "generated_reports"
    SAMPLE_DATA_DIR = BASE_DIR / "sample_data"
    DATABASE_PATH = Path(
        os.environ.get("TESTMAP_DATABASE_PATH", str(INSTANCE_DIR / "testmap.db"))
    )

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB upload limit
    ALLOWED_REQUIREMENT_EXTENSIONS = {"pdf", "docx", "csv", "xlsx", "xls", "txt", "md"}
    ALLOWED_TEST_CASE_EXTENSIONS = {"csv", "xlsx", "xls", "docx", "pdf", "txt"}

    # Smart matching & duplicate detection defaults
    MATCH_SUGGESTION_THRESHOLD = 0.28
    MATCH_HIGH_CONFIDENCE_THRESHOLD = 0.62
    DUPLICATE_THRESHOLD = 0.60

    # CSRF & Session security
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Seed realistic demo project only when DB is brand new in non-test environments
    SEED_DEMO_DATA = True


class TestingConfig(Config):
    """Configuration isolated for automated pytest runs."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SEED_DEMO_DATA = False

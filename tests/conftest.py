"""Shared isolated Flask application fixtures for TestMap pytest suites."""

from __future__ import annotations

import pytest

from app import create_app
from config import BASE_DIR, Config, TestingConfig


@pytest.fixture
def app_factory(tmp_path):
    """Create isolated Flask apps pointing SQLite/uploads/reports into tmp_path."""

    def _build(tag: str = "app", csrf_enabled: bool = False):
        base_cls = Config if csrf_enabled else TestingConfig

        class IsolatedCfg(base_cls):
            TESTING = True
            WTF_CSRF_ENABLED = csrf_enabled
            SEED_DEMO_DATA = False
            INSTANCE_DIR = tmp_path / f"inst_{tag}"
            DATABASE_PATH = INSTANCE_DIR / f"{tag}.db"
            UPLOAD_FOLDER = tmp_path / f"up_{tag}"
            REPORTS_FOLDER = tmp_path / f"rep_{tag}"
            SAMPLE_DATA_DIR = BASE_DIR / "sample_data"

        return create_app(IsolatedCfg)

    return _build

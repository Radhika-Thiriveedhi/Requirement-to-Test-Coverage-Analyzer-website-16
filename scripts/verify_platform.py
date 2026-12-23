"""Offline end-to-end smoke verification runner for TestMap."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from config import BASE_DIR, TestingConfig


def run_smoke_verification() -> dict:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)

        class SmokeCfg(TestingConfig):
            INSTANCE_DIR = root / "instance"
            UPLOAD_FOLDER = root / "uploads"
            REPORTS_FOLDER = root / "reports"
            DATABASE_PATH = INSTANCE_DIR / "smoke.db"
            SAMPLE_DATA_DIR = BASE_DIR / "sample_data"

        client = create_app(SmokeCfg).test_client()
        for route in ("/", "/dashboard", "/projects", "/requirements", "/test-cases", "/coverage-matrix", "/reports", "/api/health"):
            resp = client.get(route)
            if resp.status_code != 200:
                raise RuntimeError(f"Smoke GET {route} failed: {resp.status_code}")

"""Repository-wide hygiene, zero-duplication, and WSGI startup checks."""

from pathlib import Path

import wsgi
from scripts.check_quality import collect_quality_report

ROOT = Path(__file__).resolve().parent.parent


def test_repo_hygiene_and_duplication_zero():
    rep = collect_quality_report()
    assert rep["issues"] == []
    assert rep["code_dupes"] == 0
    assert rep["html_dupes"] == 0


def test_wsgi_application_is_initialized():
    assert wsgi.application is not None
    assert wsgi.application.url_map is not None


def test_sample_data_present():
    assert len(list((ROOT / "sample_data").iterdir())) >= 2

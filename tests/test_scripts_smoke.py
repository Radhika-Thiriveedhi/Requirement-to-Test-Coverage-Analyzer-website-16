"""Pytest assertions verifying offline QA and smoke runners succeed."""

from scripts.check_quality import collect_quality_report, main as quality_main


def test_quality_report_shows_zero_issues_and_dupes():
    rep = collect_quality_report()
    assert rep["issues"] == []
    assert rep["code_dupes"] == 0
    assert rep["html_dupes"] == 0
    assert quality_main() == 0


def test_verify_platform_smoke_main():
    from scripts.verify_platform import main, run_smoke_verification

    res = run_smoke_verification()
    assert res["ok"] is True
    assert main() == 0


def test_zero_dupes_code_and_html():
    from scripts.check_quality import find_duplicate_windows

    assert find_duplicate_windows({".py", ".js", ".css"}, 20) == 0
    assert find_duplicate_windows({".html"}, 35) == 0


def test_hygiene_checks_empty():
    from scripts.check_quality import run_hygiene_checks

    assert run_hygiene_checks() == []


def test_smoke_verifies_analytics_endpoints():
    from scripts.verify_platform import run_smoke_verification

    assert run_smoke_verification().get("analytics_checked") is True

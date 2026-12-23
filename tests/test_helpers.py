"""Unit tests for Jinja badge filters, formatting, and security helpers."""

from utils.helpers import coverage_badge_class, execution_badge_class, format_bytes, format_timestamp, priority_badge_class


def test_badge_filters_return_zero_blue_tm_classes():
    for status in ("covered", "needs_review", "suggested", "uncovered"):
        assert coverage_badge_class(status).startswith("tm-badge-")
    for prio in ("Critical", "High", "Medium", "Low"):
        assert priority_badge_class(prio).startswith("tm-badge-")
    for exec_st in ("Passed", "Failed", "Blocked", "Not Run"):
        assert execution_badge_class(exec_st).startswith("tm-badge-")


def test_format_bytes_and_timestamp():
    assert format_bytes(512) == "512 B"
    assert format_bytes(2048) == "2.0 KB"
    assert format_timestamp("") == "—"
    assert "2026" in format_timestamp("2026-12-23 10:00:00")

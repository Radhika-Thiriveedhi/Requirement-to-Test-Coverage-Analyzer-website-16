"""Unit tests for input normalization and field validators."""

from utils.validators import normalize_code, normalize_project_status, validate_required_text


def test_code_and_status_normalization():
    assert normalize_code("  req 42 ", "REQ", 1) == "REQ-42"
    assert normalize_project_status("Active") == "Active"
    assert validate_required_text("Valid Req", "Title", min_len=3)[0] is True
    assert validate_required_text("No", "Title", min_len=5)[0] is False


def test_normalize_code_blank_fallback():
    assert normalize_code("", "TC", 7) == "TC-07"


def test_sanitize_csv_types():
    from utils.validators import sanitize_csv_cell

    assert sanitize_csv_cell(None) == ""
    assert sanitize_csv_cell(42) == "42"
    assert normalize_project_status("WeirdState") == "Active"


def test_extension_checks():
    from utils.file_handler import is_allowed_extension

    assert is_allowed_extension("reqs.csv", {"csv", "md"}) is True
    assert is_allowed_extension("bad.zip", {"csv", "md"}) is False


def test_safe_file_size_missing_path(tmp_path):
    from utils.file_handler import ensure_directory, safe_file_size

    sub = tmp_path / "nested" / "dir"
    ensure_directory(sub)
    assert sub.exists() and safe_file_size(sub / "missing.pdf") == 0


def test_safe_file_size_real_file(tmp_path):
    from utils.file_handler import safe_file_size

    f = tmp_path / "data.txt"
    f.write_bytes(b"hello")
    assert safe_file_size(f) == 5

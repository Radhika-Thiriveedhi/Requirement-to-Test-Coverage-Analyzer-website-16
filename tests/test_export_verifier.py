"""Unit tests for binary report magic checks and CSV formula verification."""

from services.export_verifier import verify_binary_export_signature, verify_csv_export_formula_hygiene


def test_binary_export_signature_checks():
    assert verify_binary_export_signature(b"%PDF-1.4 content", "pdf") is True
    assert verify_binary_export_signature(b"PK\x03\x04xlsx", "excel") is True
    assert verify_binary_export_signature(b"bad", "pdf") is False


def test_csv_formula_hygiene_flags_raw_formulas():
    assert verify_csv_export_formula_hygiene("Col\n=BAD()\n")["valid"] is False
    assert verify_csv_export_formula_hygiene("Col\n'=SAFE()\n")["valid"] is True


def test_verify_csv_empty_string_returns_invalid():
    res = verify_csv_export_formula_hygiene("")
    assert res["valid"] is False and res["rows"] == 0

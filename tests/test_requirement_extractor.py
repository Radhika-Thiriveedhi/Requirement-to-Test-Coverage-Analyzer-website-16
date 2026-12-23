"""Tests for requirement extraction and text normalization."""

from __future__ import annotations

from docx import Document

from analyzer.requirement_extractor import extract_requirements_from_file
from analyzer.requirement_normalizer import normalize_requirement_text


def test_extract_requirements_from_text_spec(tmp_path):
    spec = tmp_path / "spec.txt"
    spec.write_text(
        "# Security\n"
        "REQ-01: User registration | User should be able to register | Authentication | Critical\n"
        "1. The system must lock accounts after five consecutive failed login attempts.\n",
        encoding="utf-8",
    )
    items = extract_requirements_from_file(spec)
    assert len(items) == 2
    assert items[0]["req_code"] == "REQ-01"
    assert items[0]["priority"] == "Critical"
    assert items[1]["req_code"] == "REQ-02"
    assert "lock" in items[1]["description"].lower()


def test_extract_requirements_from_docx_table(tmp_path):
    path = tmp_path / "requirements.docx"
    doc = Document()
    table = doc.add_table(rows=3, cols=4)
    headers = ["Requirement ID", "Title", "Description", "Priority"]
    for i, h in enumerate(headers):
        table.cell(0, i).text = h
    table.cell(1, 0).text = "REQ-01"
    table.cell(1, 1).text = "User registration"
    table.cell(1, 2).text = "User should be able to register"
    table.cell(1, 3).text = "Critical"
    table.cell(2, 0).text = "REQ-02"
    table.cell(2, 1).text = "User logout"
    table.cell(2, 2).text = "User should be able to log out"
    table.cell(2, 3).text = "High"
    doc.save(str(path))

    extracted = extract_requirements_from_file(path)
    assert [r["req_code"] for r in extracted] == ["REQ-01", "REQ-02"]
    assert extracted[0]["priority"] == "Critical"


def test_requirement_normalizer_stems_synonyms():
    norm = normalize_requirement_text("User registration", "User should be able to sign up and log in")
    assert "register" in norm
    assert "login" in norm


def test_extract_requirements_from_bulleted_spec():
    from analyzer.document_reader import ExtractedDocument
    from analyzer.requirement_extractor import extract_from_document

    lines = ["REQ-101: Support MFA timeout after 10 minutes.", "REQ-102: Enforce strong password entropy rules."]
    extracted = extract_from_document(ExtractedDocument(filename="spec.txt", file_type="txt", text="\n".join(lines), lines=lines))
    assert len(extracted) >= 2


def test_extract_requirements_empty_text():
    from analyzer.document_reader import ExtractedDocument
    from analyzer.requirement_extractor import extract_from_document

    assert extract_from_document(ExtractedDocument(filename="empty.txt", file_type="txt", text="", lines=[])) == []

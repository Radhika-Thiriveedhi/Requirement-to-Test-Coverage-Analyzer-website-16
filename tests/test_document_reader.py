"""Tests for PDF, Word (.docx), TXT, CSV, and Excel document readers."""

from __future__ import annotations

import pandas as pd
from docx import Document
from reportlab.pdfgen import canvas

from analyzer.csv_reader import read_tabular_file
from analyzer.document_reader import read_document


def test_read_docx_paragraphs_and_tables(tmp_path):
    docx_path = tmp_path / "reqs.docx"
    doc = Document()
    doc.add_paragraph("# Authentication")
    doc.add_paragraph("REQ-01: User should be able to register")
    table = doc.add_table(rows=2, cols=3)
    table.cell(0, 0).text = "req_id"
    table.cell(0, 1).text = "title"
    table.cell(0, 2).text = "priority"
    table.cell(1, 0).text = "REQ-02"
    table.cell(1, 1).text = "User login"
    table.cell(1, 2).text = "Critical"
    doc.save(str(docx_path))

    extracted = read_document(docx_path)
    assert extracted.file_type == "docx"
    assert "REQ-01: User should be able to register" in extracted.lines
    assert len(extracted.tables) == 1
    assert extracted.tables[0][0]["req_id"] == "REQ-02"


def test_read_pdf_document(tmp_path):
    pdf_path = tmp_path / "spec.pdf"
    c = canvas.Canvas(str(pdf_path))
    c.drawString(72, 740, "REQ-10: System shall enforce password expiry every 90 days")
    c.drawString(72, 720, "REQ-11: User should be able to download PDF reports")
    c.save()

    extracted = read_document(pdf_path)
    assert extracted.file_type == "pdf"
    assert extracted.page_count == 1
    assert any("REQ-10" in line for line in extracted.lines)


def test_read_csv_and_excel(tmp_path):
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text("Req ID,Title,Priority\nREQ-01,Register,Critical\n", encoding="utf-8")
    rows_csv = read_tabular_file(csv_path)
    assert len(rows_csv) == 1
    assert rows_csv[0]["req_id"] == "REQ-01"

    xlsx_path = tmp_path / "sample.xlsx"
    df = pd.DataFrame([{"TC ID": "TC-01", "Title": "Verify login", "Status": "Passed"}])
    df.to_excel(xlsx_path, index=False)
    rows_xlsx = read_tabular_file(xlsx_path)
    assert len(rows_xlsx) == 1
    assert rows_xlsx[0]["tc_id"] == "TC-01"


def test_read_txt_document_cleanly(tmp_path):
    from analyzer.document_reader import read_document

    f = tmp_path / "spec.txt"
    f.write_text("REQ-1: Enable 2FA for admins.", encoding="utf-8")
    doc = read_document(f)
    assert "REQ-1" in doc.text


def test_missing_file_raises_os_error(tmp_path):
    import pytest
    from analyzer.document_reader import read_document

    with pytest.raises((FileNotFoundError, ValueError)):
        read_document(tmp_path / "missing.txt")


def test_sample_data_files_are_non_empty():
    from config import BASE_DIR

    sample_dir = BASE_DIR / "sample_data"
    assert sample_dir.exists()
    files = [p for p in sample_dir.iterdir() if p.is_file()]
    assert len(files) >= 2

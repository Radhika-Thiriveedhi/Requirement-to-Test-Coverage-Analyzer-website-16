"""Tests for parsing test cases from CSV, Excel, and text formats."""

from __future__ import annotations

import pandas as pd

from analyzer.test_case_parser import parse_test_cases_from_file


def test_parse_test_cases_from_csv_with_explicit_req_link(tmp_path):
    csv_path = tmp_path / "tests.csv"
    csv_path.write_text(
        "tc_id,title,description,steps,expected_result,status\n"
        "TC-01,Verify user registration,Covers REQ-01 account signup,1. Fill form,Account created,pass\n"
        "TC-02,Verify checkout retry,Retry declined payment,1. Retry card,Order paid,blocked\n",
        encoding="utf-8",
    )
    parsed = parse_test_cases_from_file(csv_path)
    assert len(parsed) == 2
    assert parsed[0]["tc_code"] == "TC-01"
    assert parsed[0]["execution_status"] == "Passed"
    assert "REQ-01" in parsed[0]["explicit_req_codes"]
    assert parsed[1]["execution_status"] == "Blocked"


def test_parse_test_cases_from_excel(tmp_path):
    xlsx_path = tmp_path / "suite.xlsx"
    df = pd.DataFrame([
        {
            "Test ID": "TC-10",
            "Title": "Verify PDF export",
            "Description": "Export summary PDF",
            "Expected": "PDF downloads cleanly",
            "Result": "fail",
        }
    ])
    df.to_excel(xlsx_path, index=False)
    parsed = parse_test_cases_from_file(xlsx_path)
    assert len(parsed) == 1
    assert parsed[0]["tc_code"] == "TC-10"
    assert parsed[0]["execution_status"] == "Failed"


def test_parse_structured_tc_text():
    from analyzer.document_reader import ExtractedDocument
    from analyzer.test_case_parser import parse_test_cases_from_document

    lines = ["TC-201: Verify MFA prompt appears on login", "TC-202: Verify lock after 5 retries"]
    parsed = parse_test_cases_from_document(ExtractedDocument(filename="tc.txt", file_type="txt", text="\n".join(lines), lines=lines))
    assert len(parsed) >= 2


def test_parse_empty_tc_text():
    from analyzer.document_reader import ExtractedDocument
    from analyzer.test_case_parser import parse_test_cases_from_document

    assert parse_test_cases_from_document(ExtractedDocument(filename="empty.txt", file_type="txt", text="", lines=[])) == []

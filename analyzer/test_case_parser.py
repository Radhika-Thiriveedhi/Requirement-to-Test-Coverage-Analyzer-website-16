"""Parses test cases from CSV, Excel, DOCX, PDF, and plain-text files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from analyzer.csv_reader import read_tabular_file
from analyzer.document_reader import ExtractedDocument, read_document
from utils.file_handler import get_extension
from utils.text_processor import clean_whitespace, extract_explicit_req_codes
from utils.validators import normalize_code, normalize_execution_status

TC_ID_KEYS = ("tc_id", "test_id", "test_case_id", "case_id", "id", "tc_code", "code")
TITLE_KEYS = ("title", "name", "summary", "test_name", "test_title")
DESC_KEYS = ("description", "objective", "test_description", "details", "scenario")
STEPS_KEYS = ("steps", "test_steps", "procedure", "actions", "execution_steps")
EXPECTED_KEYS = ("expected_result", "expected", "expected_outcome", "outcome", "assertion")
MODULE_KEYS = ("module", "category", "component", "area", "feature", "suite")
STATUS_KEYS = ("execution_status", "status", "result", "state", "run_status")
LINKED_REQ_KEYS = ("linked_requirements", "requirement_id", "req_id", "requirements", "req_code")

TC_LINE_RE = re.compile(
    r"^(?P<code>(?:TC|TEST)[-_ ]?\d{1,5})\s*[:\-|]\s*(?P<body>.+)$",
    re.IGNORECASE,
)


def _pick_first(row: dict[str, str], keys: tuple[str, ...]) -> str:
    for key in keys:
        if key in row and row[key].strip():
            return row[key].strip()
    return ""


def _infer_module(text: str) -> str:
    lower = text.lower()
    if any(k in lower for k in ("login", "logout", "password", "register", "auth", "mfa", "session")):
        return "Authentication"
    if any(k in lower for k in ("profile", "account", "avatar", "settings")):
        return "User Profile"
    if any(k in lower for k in ("payment", "checkout", "invoice", "cart", "order", "refund")):
        return "Checkout & Payments"
    if any(k in lower for k in ("report", "export", "pdf", "csv", "dashboard")):
        return "Reporting"
    return "General"


def _derive_title(text: str, max_len: int = 72) -> str:
    cleaned = clean_whitespace(text)
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[:max_len].rsplit(' ', 1)[0]}..."


def parse_test_cases_from_records(
    records: list[dict[str, str]],
    source_file: str = "",
) -> list[dict[str, Any]]:
    """Parse structured tabular records into normalized test case payloads."""
    parsed: list[dict[str, Any]] = []
    for idx, row in enumerate(records, start=1):
        raw_code = _pick_first(row, TC_ID_KEYS)
        title = _pick_first(row, TITLE_KEYS)
        description = _pick_first(row, DESC_KEYS)
        steps = _pick_first(row, STEPS_KEYS)
        expected = _pick_first(row, EXPECTED_KEYS)
        module = _pick_first(row, MODULE_KEYS)
        status = normalize_execution_status(_pick_first(row, STATUS_KEYS))
        linked_raw = _pick_first(row, LINKED_REQ_KEYS)

        if not title and description:
            title = _derive_title(description)
        elif not description and title:
            description = title
        elif not title and not description:
            non_empty = [v for v in row.values() if v.strip()]
            if not non_empty:
                continue
            description = non_empty[0]
            title = _derive_title(description)

        tc_code = normalize_code(raw_code, "TC", idx)
        combined = f"{title} {description} {steps}"
        explicit_links = sorted(extract_explicit_req_codes(f"{linked_raw} {description} {steps}"))

        parsed.append(
            {
                "tc_code": tc_code,
                "title": clean_whitespace(title),
                "description": clean_whitespace(description),
                "steps": clean_whitespace(steps),
                "expected_result": clean_whitespace(expected),
                "module": clean_whitespace(module) if module else _infer_module(combined),
                "execution_status": status,
                "explicit_req_codes": explicit_links,
                "source_file": source_file,
            }
        )
    return parsed


def parse_test_cases_from_document(doc: ExtractedDocument) -> list[dict[str, Any]]:
    """Parse test cases from tables or structured lines in DOCX, PDF, or TXT files."""
    parsed: list[dict[str, Any]] = []
    seen_codes: set[str] = set()

    for table in doc.tables:
        for tc in parse_test_cases_from_records(table, source_file=doc.filename):
            if tc["tc_code"] not in seen_codes:
                seen_codes.add(tc["tc_code"])
                parsed.append(tc)

    auto_idx = len(parsed) + 1
    for raw_line in doc.lines:
        line = clean_whitespace(raw_line)
        match = TC_LINE_RE.match(line)
        if not match:
            continue
        code = normalize_code(match.group("code"), "TC", auto_idx)
        body = match.group("body").strip()
        parts = [p.strip() for p in body.split("|")]
        title = parts[0]
        description = parts[1] if len(parts) >= 2 and parts[1] else parts[0]
        steps = parts[2] if len(parts) >= 3 else ""
        expected = parts[3] if len(parts) >= 4 else ""
        status = normalize_execution_status(parts[4]) if len(parts) >= 5 else "Not Run"

        if code not in seen_codes:
            seen_codes.add(code)
            parsed.append(
                {
                    "tc_code": code,
                    "title": title,
                    "description": description,
                    "steps": steps,
                    "expected_result": expected,
                    "module": _infer_module(f"{title} {description}"),
                    "execution_status": status,
                    "explicit_req_codes": sorted(extract_explicit_req_codes(f"{description} {steps}")),
                    "source_file": doc.filename,
                }
            )
            auto_idx += 1

    return parsed


def parse_test_cases_from_file(file_path: str | Path) -> list[dict[str, Any]]:
    """High-level test case parser dispatching tabular vs document files."""
    path = Path(file_path)
    ext = get_extension(path.name)
    if ext in {"csv", "xlsx", "xls"}:
        return parse_test_cases_from_records(read_tabular_file(path), source_file=path.name)
    return parse_test_cases_from_document(read_document(path))

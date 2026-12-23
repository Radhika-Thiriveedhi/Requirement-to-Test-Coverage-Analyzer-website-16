"""Extracts structured requirements from CSV, Excel, PDF, Word, and plain text files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from analyzer.csv_reader import read_tabular_file
from analyzer.document_reader import ExtractedDocument, read_document
from utils.file_handler import get_extension
from utils.text_processor import clean_whitespace
from utils.validators import normalize_code, normalize_priority

REQ_ID_KEYS = ("req_id", "requirement_id", "id", "code", "req_code", "identifier")
TITLE_KEYS = ("title", "name", "summary", "requirement_title", "short_name")
DESC_KEYS = ("description", "requirement", "statement", "details", "text", "body", "specification")
CAT_KEYS = ("category", "module", "section", "domain", "area", "component", "type")
PRIO_KEYS = ("priority", "severity", "criticality", "importance")

EXPLICIT_LINE_RE = re.compile(
    r"^(?P<code>(?:REQ|FR|NFR|BR|SR)[-_ ]?\d{1,5})\s*[:\-|]\s*(?P<body>.+)$",
    re.IGNORECASE,
)
NUMBERED_LINE_RE = re.compile(r"^(?:\d+(?:\.\d+)*[.)]|[-*•])\s+(?P<body>.+)$")
HEADING_RE = re.compile(r"^(?:#{1,3}\s+|(?:section|module|category)\s*[:\-]\s*)(?P<cat>.+)$", re.IGNORECASE)


def _pick_first(row: dict[str, str], keys: tuple[str, ...]) -> str:
    for key in keys:
        if key in row and row[key].strip():
            return row[key].strip()
    return ""


def _infer_priority(text: str) -> str:
    lower = text.lower()
    if any(k in lower for k in ("critical", "must", "security", "encrypt", "payment", "auth", "login", "password", "lockout")):
        return "Critical" if any(k in lower for k in ("critical", "security", "payment", "encrypt")) else "High"
    if any(k in lower for k in ("should", "shall", "required")):
        return "Medium"
    return "Medium"


def _infer_category(text: str, default_category: str = "Functional") -> str:
    lower = text.lower()
    if any(k in lower for k in ("login", "logout", "password", "register", "auth", "mfa", "session", "permission", "role")):
        return "Authentication & Access"
    if any(k in lower for k in ("payment", "billing", "invoice", "checkout", "refund", "card")):
        return "Payments & Billing"
    if any(k in lower for k in ("export", "report", "pdf", "excel", "csv", "dashboard", "analytics")):
        return "Reporting & Export"
    if any(k in lower for k in ("performance", "latency", "uptime", "response time", "throughput", "backup")):
        return "Non-Functional"
    return default_category


def _derive_title(description: str, max_len: int = 72) -> str:
    cleaned = clean_whitespace(description)
    if len(cleaned) <= max_len:
        return cleaned
    clipped = cleaned[:max_len].rsplit(" ", 1)[0]
    return f"{clipped}..."


def extract_from_records(
    records: list[dict[str, str]],
    source_file: str = "",
) -> list[dict[str, Any]]:
    """Extract normalized requirement dictionaries from structured tabular rows."""
    extracted: list[dict[str, Any]] = []
    for idx, row in enumerate(records, start=1):
        raw_code = _pick_first(row, REQ_ID_KEYS)
        title = _pick_first(row, TITLE_KEYS)
        description = _pick_first(row, DESC_KEYS)

        # Support minimal 2-column CSVs where title or description holds the text
        if not description and title:
            description = title
        elif not title and description:
            title = _derive_title(description)
        elif not title and not description:
            non_empty = [v for v in row.values() if v.strip()]
            if not non_empty:
                continue
            description = non_empty[-1]
            title = _derive_title(description)

        req_code = normalize_code(raw_code, "REQ", idx)
        raw_cat = _pick_first(row, CAT_KEYS)
        category = raw_cat if raw_cat else _infer_category(f"{title} {description}")
        raw_prio = _pick_first(row, PRIO_KEYS)
        priority = normalize_priority(raw_prio) if raw_prio else _infer_priority(f"{title} {description}")

        extracted.append(
            {
                "req_code": req_code,
                "title": clean_whitespace(title),
                "description": clean_whitespace(description),
                "category": clean_whitespace(category),
                "priority": priority,
                "source_file": source_file,
            }
        )
    return extracted


def extract_from_document(doc: ExtractedDocument) -> list[dict[str, Any]]:
    """Extract requirements from an ExtractedDocument (tables first, then text lines)."""
    results: list[dict[str, Any]] = []
    seen_codes: set[str] = set()

    for table in doc.tables:
        for req in extract_from_records(table, source_file=doc.filename):
            if req["req_code"] not in seen_codes:
                seen_codes.add(req["req_code"])
                results.append(req)

    current_category = "Functional"
    auto_idx = len(results) + 1

    for raw_line in doc.lines:
        line = clean_whitespace(raw_line)
        if not line:
            continue

        heading_match = HEADING_RE.match(line)
        if heading_match:
            current_category = clean_whitespace(heading_match.group("cat")).strip(":") or current_category
            continue

        explicit = EXPLICIT_LINE_RE.match(line)
        if explicit:
            code = normalize_code(explicit.group("code"), "REQ", auto_idx)
            body = explicit.group("body").strip()
            parts = [p.strip() for p in body.split("|")]
            if len(parts) >= 2:
                title = parts[0]
                description = parts[1] if len(parts) >= 2 else parts[0]
                cat = parts[2] if len(parts) >= 3 and parts[2] else _infer_category(body, current_category)
                prio = normalize_priority(parts[3]) if len(parts) >= 4 and parts[3] else _infer_priority(body)
            else:
                description = body
                title = _derive_title(body)
                cat = _infer_category(body, current_category)
                prio = _infer_priority(body)

            if code not in seen_codes:
                seen_codes.add(code)
                results.append(
                    {
                        "req_code": code,
                        "title": title,
                        "description": description,
                        "category": cat,
                        "priority": prio,
                        "source_file": doc.filename,
                    }
                )
                auto_idx += 1
            continue

        # Capture requirement-like numbered or modal statements ("shall", "must", "should")
        numbered = NUMBERED_LINE_RE.match(line)
        candidate_text = numbered.group("body").strip() if numbered else line
        lower = candidate_text.lower()
        is_req_sentence = (
            len(candidate_text) >= 15
            and (
                numbered is not None
                or any(modal in lower for modal in ("shall ", "must ", "should be able", "should allow", "needs to "))
            )
        )
        if is_req_sentence:
            code = f"REQ-{auto_idx:02d}"
            while code in seen_codes:
                auto_idx += 1
                code = f"REQ-{auto_idx:02d}"
            seen_codes.add(code)
            results.append(
                {
                    "req_code": code,
                    "title": _derive_title(candidate_text),
                    "description": candidate_text,
                    "category": _infer_category(candidate_text, current_category),
                    "priority": _infer_priority(candidate_text),
                    "source_file": doc.filename,
                }
            )
            auto_idx += 1

    return results


def extract_requirements_from_file(file_path: str | Path) -> list[dict[str, Any]]:
    """High-level extractor dispatching tabular vs document requirement files."""
    path = Path(file_path)
    ext = get_extension(path.name)
    if ext in {"csv", "xlsx", "xls"}:
        records = read_tabular_file(path)
        return extract_from_records(records, source_file=path.name)
    doc = read_document(path)
    return extract_from_document(doc)

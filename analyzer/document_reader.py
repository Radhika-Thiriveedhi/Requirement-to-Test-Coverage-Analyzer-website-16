"""Readers for PDF, Word (.docx), and plain-text requirement/test documents."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

from utils.file_handler import get_extension


@dataclass
class ExtractedDocument:
    """Normalized container representing text lines and tables extracted from a document."""

    filename: str
    file_type: str
    text: str
    lines: list[str] = field(default_factory=list)
    tables: list[list[dict[str, str]]] = field(default_factory=list)
    page_count: int = 1


def read_pdf(file_path: str | Path) -> ExtractedDocument:
    """Extract text and lines from a PDF document using pypdf."""
    path = Path(file_path)
    reader = PdfReader(str(path))
    pages_text: list[str] = []
    for page in reader.pages:
        extracted = page.extract_text() or ""
        if extracted.strip():
            pages_text.append(extracted)
    full_text = "\n".join(pages_text)
    lines = [line.strip() for line in full_text.splitlines() if line.strip()]
    return ExtractedDocument(
        filename=path.name,
        file_type="pdf",
        text=full_text,
        lines=lines,
        tables=[],
        page_count=max(len(reader.pages), 1),
    )


def _extract_docx_tables(doc: Document) -> list[list[dict[str, str]]]:
    """Convert non-empty Word tables into lists of header-keyed row dicts."""
    parsed_tables: list[list[dict[str, str]]] = []
    for table in doc.tables:
        raw_rows = [
            [cell.text.strip() for cell in row.cells]
            for row in table.rows
        ]
        raw_rows = [r for r in raw_rows if any(cell for cell in r)]
        if len(raw_rows) < 2:
            continue
        headers = [h.lower().replace(" ", "_") or f"col_{idx}" for idx, h in enumerate(raw_rows[0])]
        dict_rows: list[dict[str, str]] = []
        for row in raw_rows[1:]:
            row_dict = {
                headers[idx]: (row[idx] if idx < len(row) else "")
                for idx in range(len(headers))
            }
            if any(v.strip() for v in row_dict.values()):
                dict_rows.append(row_dict)
        if dict_rows:
            parsed_tables.append(dict_rows)
    return parsed_tables


def read_docx(file_path: str | Path) -> ExtractedDocument:
    """Extract paragraphs and structured tables from a Word (.docx) file."""
    path = Path(file_path)
    doc = Document(str(path))
    lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    tables = _extract_docx_tables(doc)
    full_text = "\n".join(lines)
    return ExtractedDocument(
        filename=path.name,
        file_type="docx",
        text=full_text,
        lines=lines,
        tables=tables,
        page_count=1,
    )


def read_text_file(file_path: str | Path) -> ExtractedDocument:
    """Extract lines from plain text or markdown documents with encoding fallback."""
    path = Path(file_path)
    raw_bytes = path.read_bytes()
    content = ""
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            content = raw_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    return ExtractedDocument(
        filename=path.name,
        file_type=get_extension(path.name) or "txt",
        text=content,
        lines=lines,
        tables=[],
        page_count=1,
    )


def read_document(file_path: str | Path) -> ExtractedDocument:
    """Dispatch document reading by file extension (.pdf, .docx, .txt, .md)."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {path}")

    ext = get_extension(path.name)
    if ext == "pdf":
        return read_pdf(path)
    if ext == "docx":
        return read_docx(path)
    if ext in {"txt", "md"}:
        return read_text_file(path)
    raise ValueError(f"Unsupported document extension '.{ext}' for {path.name}.")


def summarize_document_metadata(doc: ExtractedDocument) -> dict[str, Any]:
    """Return lightweight metadata describing an extracted document."""
    return {
        "filename": doc.filename,
        "file_type": doc.file_type,
        "line_count": len(doc.lines),
        "table_count": len(doc.tables),
        "page_count": doc.page_count,
    }

"""Offline verification helpers for generated PDF, XLSX, and CSV reports."""

from __future__ import annotations

import csv
import io

FORMULA_PREFIXES = ("=", "+", "-", "@")


def verify_binary_export_signature(payload: bytes, fmt: str) -> bool:
    """Confirm PDF (%PDF) or XLSX (PK) export payloads carry expected file magic bytes."""
    norm = (fmt or "").strip().lower()
    if norm == "pdf":
        return payload.startswith(b"%PDF-")
    if norm in ("excel", "xlsx"):
        return payload.startswith(b"PK")
    return False


def verify_csv_export_formula_hygiene(csv_text: str) -> dict[str, object]:
    """Ensure exported CSV data rows contain zero unescaped formula prefixes."""
    rows = list(csv.reader(io.StringIO(csv_text or "")))
    if not rows:
        return {"valid": False, "rows": 0, "unsafe_cells": 0}
    unsafe = sum(1 for row in rows[1:] for cell in row if cell and cell[0] in FORMULA_PREFIXES)
    return {"valid": unsafe == 0, "rows": max(0, len(rows) - 1), "unsafe_cells": unsafe}

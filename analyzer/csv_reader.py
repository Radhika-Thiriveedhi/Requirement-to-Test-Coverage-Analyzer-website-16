"""Readers for CSV and Excel (.xlsx / .xls) requirement and test case files."""

from __future__ import annotations

from pathlib import Path
import re

import pandas as pd

from utils.file_handler import get_extension


def _normalize_column_name(name: object) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")
    return cleaned or "column"


def _dataframe_to_records(df: pd.DataFrame) -> list[dict[str, str]]:
    if df is None or df.empty:
        return []
    df = df.dropna(how="all").fillna("")
    df.columns = [_normalize_column_name(col) for col in df.columns]
    records: list[dict[str, str]] = []
    for raw_row in df.to_dict(orient="records"):
        cleaned = {str(k): str(v).strip() for k, v in raw_row.items()}
        if any(cleaned.values()):
            records.append(cleaned)
    return records


def read_csv_file(file_path: str | Path) -> list[dict[str, str]]:
    """Read a CSV file into normalized string dictionaries with encoding fallback."""
    path = Path(file_path)
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding=encoding)
            return _dataframe_to_records(df)
        except UnicodeDecodeError as exc:
            last_error = exc
            continue
    if last_error:
        raise last_error
    return []


def read_excel_file(file_path: str | Path) -> list[dict[str, str]]:
    """Read all non-empty sheets of an Excel workbook into normalized row dicts."""
    path = Path(file_path)
    sheets = pd.read_excel(path, sheet_name=None, dtype=str, keep_default_na=False)
    combined: list[dict[str, str]] = []
    for _sheet_name, df in sheets.items():
        combined.extend(_dataframe_to_records(df))
    return combined


def read_tabular_file(file_path: str | Path) -> list[dict[str, str]]:
    """Dispatch CSV or Excel reading based on file extension."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Tabular file not found: {path}")
    ext = get_extension(path.name)
    if ext == "csv":
        return read_csv_file(path)
    if ext in {"xlsx", "xls"}:
        return read_excel_file(path)
    raise ValueError(f"Unsupported tabular file extension '.{ext}' for {path.name}.")

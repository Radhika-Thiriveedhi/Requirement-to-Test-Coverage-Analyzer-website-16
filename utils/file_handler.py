"""Safe filesystem upload and storage utilities for TestMap."""

from __future__ import annotations

import uuid
from pathlib import Path

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


def ensure_directory(path: str | Path) -> Path:
    """Ensure a directory exists and return it as a Path."""
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def get_extension(filename: str) -> str:
    """Return the lowercase file extension without leading dot."""
    if not filename or "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].strip().lower()


def is_allowed_extension(filename: str, allowed: set[str]) -> bool:
    """Return True if filename has an extension in the allowed set."""
    ext = get_extension(filename)
    return bool(ext and ext in {item.lower() for item in allowed})


def save_uploaded_file(file_storage: FileStorage, upload_dir: str | Path) -> tuple[Path, str]:
    """Save an uploaded file with a collision-safe prefix and return (saved_path, original_name)."""
    ensure_directory(upload_dir)
    original_name = secure_filename(file_storage.filename or "uploaded_file")
    if not original_name:
        original_name = "uploaded_file.txt"
    unique_name = f"{uuid.uuid4().hex[:10]}_{original_name}"
    destination = Path(upload_dir) / unique_name
    file_storage.save(str(destination))
    return destination, original_name


def safe_file_size(path: str | Path) -> int:
    """Return file size in bytes or 0 if unavailable."""
    target = Path(path)
    try:
        return target.stat().st_size if target.exists() else 0
    except OSError:
        return 0

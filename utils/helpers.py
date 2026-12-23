"""Template formatting helpers, CSRF security tokens, and response headers for TestMap."""

from __future__ import annotations

import hmac
import secrets
from datetime import datetime
from typing import Any

from flask import session


def generate_csrf_token() -> str:
    """Return or create the per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_hex(24)
        session["_csrf_token"] = token
    return token


def validate_csrf_token(submitted: str | None) -> bool:
    """Constant-time validation of submitted CSRF token against session token."""
    expected = session.get("_csrf_token")
    if not expected or not submitted:
        return False
    return hmac.compare_digest(str(expected), str(submitted))


def apply_security_headers(response: Any) -> Any:
    """Attach sensible browser hardening headers to Flask responses."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


def format_bytes(size: int | float | None) -> str:
    """Format byte counts cleanly for display."""
    val = float(size or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024.0 or unit == "GB":
            return f"{int(val)} {unit}" if unit == "B" else f"{val:.1f} {unit}"
        val /= 1024.0
    return "0 B"


def format_timestamp(ts: str | None) -> str:
    """Format ISO-8601 UTC string cleanly for human reading."""
    if not ts:
        return "—"
    try:
        dt = datetime.strptime(ts[:19], "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%b %d, %Y %H:%M")
    except ValueError:
        return str(ts)


def coverage_badge_class(status: str | None) -> str:
    """Map requirement coverage status to a semantic CSS badge class (zero blue)."""
    key = (status or "").strip().lower()
    if key == "covered":
        return "tm-badge-sage"
    if key == "needs_review":
        return "tm-badge-copper"
    if key == "suggested":
        return "tm-badge-amber"
    return "tm-badge-crimson"


def priority_badge_class(priority: str | None) -> str:
    """Map requirement priority to a semantic CSS badge class (zero blue)."""
    key = (priority or "").strip().lower()
    if key == "critical":
        return "tm-badge-crimson"
    if key == "high":
        return "tm-badge-copper"
    if key == "medium":
        return "tm-badge-amber"
    return "tm-badge-taupe"


def execution_badge_class(status: str | None) -> str:
    """Map test execution status to a semantic CSS badge class (zero blue)."""
    key = (status or "").strip().lower()
    if key == "passed":
        return "tm-badge-sage"
    if key == "failed":
        return "tm-badge-crimson"
    if key == "blocked":
        return "tm-badge-amber"
    return "tm-badge-taupe"

from urllib.parse import urlparse


def is_safe_redirect_url(target: str) -> bool:
    """Validate that a redirect destination stays strictly on local origin."""
    cleaned = (target or "").strip()
    if not cleaned or cleaned.startswith("//") or "\\" in cleaned:
        return False
    parsed = urlparse(cleaned)
    return not parsed.scheme and not parsed.netloc and cleaned.startswith("/")


def audit_runtime_config(config_obj) -> dict:
    """Summarize Flask runtime security flags cleanly."""
    secret = str(config_obj.get("SECRET_KEY", ""))
    weak = len(secret) < 20 or "workbench-secret" in secret or "dev" in secret.lower()
    return {
        "csrf_enabled": bool(config_obj.get("WTF_CSRF_ENABLED", False)),
        "httponly_cookie": bool(config_obj.get("SESSION_COOKIE_HTTPONLY", False)),
        "samesite": str(config_obj.get("SESSION_COOKIE_SAMESITE", "")),
        "testing": bool(config_obj.get("TESTING", False)),
        "max_content_mb": round(int(config_obj.get("MAX_CONTENT_LENGTH", 0)) / (1024 * 1024), 2),
        "weak_secret_warning": weak,
    }

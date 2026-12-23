"""Security tests covering headers, CSRF guards, redirect safety, and runtime posture."""

import pytest

from utils.helpers import audit_runtime_config, is_safe_redirect_url


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/dashboard", True),
        ("/coverage-matrix?project_id=1", True),
        ("//evil.example/hijack", False),
        ("https://external.example/phish", False),
        ("/\\bad", False),
        ("", False),
    ],
)
def test_is_safe_redirect_url(target, expected):
    assert is_safe_redirect_url(target) is expected


def test_runtime_config_audit_flags_default_secret(app_factory):
    app = app_factory("cfg", csrf_enabled=True)
    rep = audit_runtime_config(app.config)
    assert rep["csrf_enabled"] is True
    assert rep["httponly_cookie"] is True
    assert rep["weak_secret_warning"] is True


def test_coop_header_and_csrf_403(app_factory):
    client = app_factory("csrf", csrf_enabled=True).test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
    blocked = client.post("/projects/create", data={"code": "SEC-1", "name": "Blocked"})
    assert blocked.status_code == 403


def test_csv_formula_cell_escaping():
    from utils.validators import sanitize_csv_cell

    for dangerous in ("=CMD()", "+1+1", "-2+3", "@SUM"):
        assert sanitize_csv_cell(dangerous).startswith("'")
    assert sanitize_csv_cell("REQ-001") == "REQ-001"


def test_404_error_template_returns_404(app_factory):
    client = app_factory("e404").test_client()
    assert client.get("/missing-testmap-endpoint").status_code == 404


def test_audit_runtime_config_short_secret():
    rep = audit_runtime_config({"SECRET_KEY": "tiny", "WTF_CSRF_ENABLED": True, "SESSION_COOKIE_HTTPONLY": True})
    assert rep["weak_secret_warning"] is True


def test_session_cookie_flags_defaults(app_factory):
    app = app_factory("cookies", csrf_enabled=True)
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_x_frame_options_present(app_factory):
    resp = app_factory("xfo").test_client().get("/dashboard")
    assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"

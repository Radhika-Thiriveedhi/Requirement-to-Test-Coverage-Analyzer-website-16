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

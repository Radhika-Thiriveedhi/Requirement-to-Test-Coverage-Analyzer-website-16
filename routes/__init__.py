"""Flask blueprint registration and shared request context helpers for TestMap."""

from __future__ import annotations

from typing import Any

from flask import Flask, request, session

from database.db import get_db
from models.project_model import ProjectModel
from services.project_service import list_projects, resolve_active_project


def get_active_project_context(
    explicit_project_id: int | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Resolve the active project from query/form/session and return (project, all_projects)."""
    conn = get_db()
    all_projects = list_projects(conn)

    raw_id = explicit_project_id
    if raw_id is None:
        raw_arg = request.args.get("project_id") or request.form.get("project_id")
        if raw_arg and str(raw_arg).isdigit():
            raw_id = int(raw_arg)

    active = resolve_active_project(
        conn,
        requested_project_id=raw_id,
        session_project_id=session.get("active_project_id"),
    )
    if active:
        session["active_project_id"] = int(active["id"])
    return active, all_projects


def register_blueprints(app: Flask) -> None:
    """Register all TestMap route blueprints."""
    from routes.api_routes import api_bp
    from routes.coverage_routes import coverage_bp
    from routes.main_routes import main_bp
    from routes.project_routes import project_bp
    from routes.report_routes import report_bp
    from routes.requirement_routes import requirement_bp
    from routes.test_case_routes import test_case_bp
    from routes.upload_routes import upload_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(project_bp)
    app.register_blueprint(requirement_bp)
    app.register_blueprint(test_case_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(coverage_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(api_bp)

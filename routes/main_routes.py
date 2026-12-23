"""Main workspace overview and analytics dashboard routes."""

from __future__ import annotations

from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_db
from models.analysis_model import AnalysisModel
from routes import get_active_project_context
from services.project_service import load_auth_example_project, load_shopflow_demo_project

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render the TestMap workspace landing overview."""
    conn = get_db()
    project, projects = get_active_project_context()

    workspace_totals = {
        "projects": len(projects),
        "requirements": sum(int(p.get("requirement_count") or 0) for p in projects),
        "test_cases": sum(int(p.get("test_case_count") or 0) for p in projects),
        "avg_coverage": round(
            sum(float(p["latest_coverage"]) for p in projects if p.get("latest_coverage") is not None)
            / max(sum(1 for p in projects if p.get("latest_coverage") is not None), 1),
            1,
        )
        if any(p.get("latest_coverage") is not None for p in projects)
        else 0.0,
    }

    summary = AnalysisEngine.build_project_summary(conn, int(project["id"])) if project else None
    return render_template(
        "index.html",
        project=project,
        projects=projects,
        workspace_totals=workspace_totals,
        summary=summary,
    )


@main_bp.route("/dashboard")
def dashboard():
    """Render the active project's QA coverage and execution dashboard."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "dashboard.html",
            project=None,
            projects=projects,
            summary=None,
            snapshots=[],
        )

    summary = AnalysisEngine.build_project_summary(conn, int(project["id"]))
    snapshots = AnalysisModel.list_snapshots(conn, int(project["id"]))
    return render_template(
        "dashboard.html",
        project=project,
        projects=projects,
        summary=summary,
        snapshots=snapshots,
    )


@main_bp.route("/switch-project", methods=["POST"])
def switch_project():
    """Persist selected project in session and navigate cleanly back."""
    raw_id = request.form.get("project_id", "")
    if raw_id.isdigit():
        session["active_project_id"] = int(raw_id)
    next_url = request.form.get("next", "")
    # Allow only local relative redirects to prevent open redirects
    parsed = urlparse(next_url)
    if next_url and not parsed.netloc and not parsed.scheme and next_url.startswith("/"):
        return redirect(next_url)
    return redirect(url_for("main.dashboard"))


@main_bp.route("/load-sample-dataset", methods=["POST"])
def load_sample_dataset():
    """Load one of the built-in realistic sample datasets into SQLite."""
    conn = get_db()
    dataset = request.form.get("dataset", "auth")
    if dataset == "shopflow":
        pid = load_shopflow_demo_project(conn)
        flash("Loaded ShopFlow Checkout & Billing sample project.", "success")
    else:
        pid = load_auth_example_project(conn)
        flash("Loaded Customer Auth & Profile Portal (5 requirements, 80% baseline).", "success")
    session["active_project_id"] = pid
    return redirect(url_for("main.dashboard", project_id=pid))

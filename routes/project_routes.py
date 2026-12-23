"""Project directory, creation, details, snapshots, and deletion routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_db
from models.analysis_model import AnalysisModel
from models.project_model import ProjectModel
from routes import get_active_project_context
from services.project_service import (
    create_project,
    delete_project,
    list_projects,
    update_project,
)
from utils.validators import VALID_PROJECT_STATUSES, validate_required_text

project_bp = Blueprint("projects", __name__)


@project_bp.route("/projects")
def list_all_projects():
    """List all TestMap projects with live coverage and item counts."""
    conn = get_db()
    project, _ = get_active_project_context()
    projects = list_projects(conn)
    search = request.args.get("search", "").strip()
    if search:
        q = search.lower()
        projects = [
            p
            for p in projects
            if q in p["name"].lower() or q in p["code"].lower() or q in p["owner"].lower()
        ]
    return render_template(
        "projects.html",
        project=project,
        projects=list_projects(conn),
        filtered_projects=projects,
        search=search,
    )


@project_bp.route("/projects/create", methods=["GET", "POST"])
def create():
    """Create a new requirement-to-test project workspace."""
    conn = get_db()
    project, projects = get_active_project_context()

    if request.method == "POST":
        code = request.form.get("code", "")
        name = request.form.get("name", "")
        version = request.form.get("version", "v1.0")
        owner = request.form.get("owner", "QA Engineering")
        description = request.form.get("description", "")
        status = request.form.get("status", "Active")

        ok_name, err_name = validate_required_text(name, "Project name", min_len=2)
        ok_code, err_code = validate_required_text(code, "Project code", min_len=2)
        if not ok_name or not ok_code:
            flash(err_name or err_code, "danger")
            return render_template(
                "create_project.html",
                project=project,
                projects=projects,
                statuses=VALID_PROJECT_STATUSES,
                form_data=request.form,
            )
        try:
            pid = create_project(conn, code, name, version, owner, description, status)
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template(
                "create_project.html",
                project=project,
                projects=projects,
                statuses=VALID_PROJECT_STATUSES,
                form_data=request.form,
            )

        session["active_project_id"] = pid
        flash(f"Project '{name.strip()}' created. Upload requirements or add test cases to begin.", "success")
        return redirect(url_for("projects.details", project_id=pid))

    return render_template(
        "create_project.html",
        project=project,
        projects=projects,
        statuses=VALID_PROJECT_STATUSES,
        form_data={},
    )


@project_bp.route("/projects/<int:project_id>")
def details(project_id: int):
    """Display detailed configuration, metrics, and snapshot history for a project."""
    conn = get_db()
    target = ProjectModel.get_by_id(conn, project_id)
    if not target:
        return render_template("404.html"), 404
    session["active_project_id"] = project_id
    projects = list_projects(conn)
    summary = AnalysisEngine.build_project_summary(conn, project_id)
    snapshots = AnalysisModel.list_snapshots(conn, project_id)
    return render_template(
        "project_details.html",
        project=target,
        projects=projects,
        summary=summary,
        snapshots=snapshots,
        statuses=VALID_PROJECT_STATUSES,
    )


@project_bp.route("/projects/<int:project_id>/update", methods=["POST"])
def edit(project_id: int):
    """Update metadata for an existing project."""
    conn = get_db()
    target = ProjectModel.get_by_id(conn, project_id)
    if not target:
        return render_template("404.html"), 404

    name = request.form.get("name", "")
    ok, err = validate_required_text(name, "Project name", min_len=2)
    if not ok:
        flash(err, "danger")
        return redirect(url_for("projects.details", project_id=project_id))

    update_project(
        conn,
        project_id=project_id,
        name=name,
        version=request.form.get("version", target["version"]),
        owner=request.form.get("owner", target["owner"]),
        description=request.form.get("description", target["description"]),
        status=request.form.get("status", target["status"]),
    )
    flash("Project details updated.", "success")
    return redirect(url_for("projects.details", project_id=project_id))


@project_bp.route("/projects/<int:project_id>/snapshot", methods=["POST"])
def create_snapshot(project_id: int):
    """Capture a named coverage baseline snapshot for version-to-version comparison."""
    conn = get_db()
    target = ProjectModel.get_by_id(conn, project_id)
    if not target:
        return render_template("404.html"), 404
    label = request.form.get("snapshot_label", "").strip() or f"{target['version']} Checkpoint"
    AnalysisEngine.run_full_analysis(
        conn, project_id=project_id, save_snapshot=True, snapshot_label=label
    )
    flash(f"Saved coverage snapshot '{label}'.", "success")
    return redirect(url_for("projects.details", project_id=project_id))


@project_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
def remove(project_id: int):
    """Delete a project and switch active session gracefully."""
    conn = get_db()
    target = ProjectModel.get_by_id(conn, project_id)
    if not target:
        return render_template("404.html"), 404
    delete_project(conn, project_id)
    if session.get("active_project_id") == project_id:
        session.pop("active_project_id", None)
    flash(f"Project '{target['name']}' deleted.", "warning")
    return redirect(url_for("projects.list_all_projects"))

"""Requirement listing, creation, editing, change-impact resolution, and deletion routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database.db import get_db
from models.requirement_model import RequirementModel
from routes import get_active_project_context
from services.requirement_service import (
    create_requirement,
    delete_requirement,
    list_requirements_with_coverage,
    resolve_requirement_impact,
    update_requirement,
)
from utils.validators import VALID_PRIORITIES, validate_required_text

requirement_bp = Blueprint("requirements", __name__)


def _render_requirement_form(project, projects, suggested_code, editing=None, form_data=None):
    return render_template(
        "add_requirement.html",
        project=project,
        projects=projects,
        priorities=VALID_PRIORITIES,
        suggested_code=suggested_code,
        editing=editing,
        form_data={} if form_data is None else form_data,
    )


def _validate_requirement_fields(title: str, description: str) -> str | None:
    ok_title, err_title = validate_required_text(title, "Requirement title", min_len=3)
    ok_desc, err_desc = validate_required_text(description, "Requirement description", min_len=5)
    if not ok_title or not ok_desc:
        return err_title or err_desc
    return None


@requirement_bp.route("/requirements")
def list_requirements():
    """Display project requirements with live coverage status, impact alerts, and filters."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "requirements.html",
            project=None,
            projects=projects,
            requirements=[],
            categories=[],
            priorities=VALID_PRIORITIES,
            filters={},
        )

    pid = int(project["id"])
    category = request.args.get("category", "")
    priority = request.args.get("priority", "")
    coverage = request.args.get("coverage", "")
    search = request.args.get("search", "")

    items = list_requirements_with_coverage(
        conn, pid, category=category, priority=priority, coverage_filter=coverage, search=search
    )
    categories = RequirementModel.categories_for_project(conn, pid)
    impact_count = sum(1 for r in items if r.get("impact_flag"))

    return render_template(
        "requirements.html",
        project=project,
        projects=projects,
        requirements=items,
        categories=categories,
        priorities=VALID_PRIORITIES,
        impact_count=impact_count,
        filters={
            "category": category,
            "priority": priority,
            "coverage": coverage,
            "search": search,
        },
    )


@requirement_bp.route("/requirements/add", methods=["GET", "POST"])
def add_requirement():
    """Add a new requirement manually to the active project."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        flash("Create a project first before adding requirements.", "warning")
        return redirect(url_for("projects.create"))

    pid = int(project["id"])
    suggested_code = RequirementModel.next_code(conn, pid)

    if request.method == "POST":
        req_code = request.form.get("req_code", suggested_code)
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        category = request.form.get("category", "Functional")
        priority = request.form.get("priority", "Medium")

        ok_title, err_title = validate_required_text(title, "Requirement title", min_len=3)
        ok_desc, err_desc = validate_required_text(description, "Requirement description", min_len=5)
        if not ok_title or not ok_desc:
            flash(err_title or err_desc, "danger")
            return render_template(
                "add_requirement.html",
                project=project,
                projects=projects,
                priorities=VALID_PRIORITIES,
                suggested_code=suggested_code,
                editing=None,
                form_data=request.form,
            )

        try:
            create_requirement(conn, pid, req_code, title, description, category, priority)
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template(
                "add_requirement.html",
                project=project,
                projects=projects,
                priorities=VALID_PRIORITIES,
                suggested_code=suggested_code,
                editing=None,
                form_data=request.form,
            )

        flash(f"Requirement {req_code.upper()} added and analyzed for candidate test matches.", "success")
        return redirect(url_for("requirements.list_requirements", project_id=pid))

    return render_template(
        "add_requirement.html",
        project=project,
        projects=projects,
        priorities=VALID_PRIORITIES,
        suggested_code=suggested_code,
        editing=None,
        form_data={},
    )


@requirement_bp.route("/requirements/<int:req_id>/edit", methods=["GET", "POST"])
def edit_requirement(req_id: int):
    """Edit an existing requirement and trigger Change Impact review if wording changes."""
    conn = get_db()
    req = RequirementModel.get_by_id(conn, req_id)
    if not req:
        return render_template("404.html"), 404

    project, projects = get_active_project_context(int(req["project_id"]))

    if request.method == "POST":
        req_code = request.form.get("req_code", req["req_code"])
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        category = request.form.get("category", req["category"])
        priority = request.form.get("priority", req["priority"])
        change_note = request.form.get("change_note", "")

        ok_title, err_title = validate_required_text(title, "Requirement title", min_len=3)
        ok_desc, err_desc = validate_required_text(description, "Requirement description", min_len=5)
        if not ok_title or not ok_desc:
            flash(err_title or err_desc, "danger")
            return render_template(
                "add_requirement.html",
                project=project,
                projects=projects,
                priorities=VALID_PRIORITIES,
                suggested_code=req["req_code"],
                editing=req,
                form_data=request.form,
            )

        impacted = update_requirement(
            conn, req_id, req_code, title, description, category, priority, change_note
        )
        if impacted:
            flash(
                f"Updated {req_code.upper()}. {impacted} linked test mapping(s) flagged for Change Impact review.",
                "warning",
            )
        else:
            flash(f"Requirement {req_code.upper()} updated.", "success")
        return redirect(url_for("requirements.list_requirements", project_id=req["project_id"]))

    return render_template(
        "add_requirement.html",
        project=project,
        projects=projects,
        priorities=VALID_PRIORITIES,
        suggested_code=req["req_code"],
        editing=req,
        form_data=req,
    )


@requirement_bp.route("/requirements/<int:req_id>/resolve-impact", methods=["POST"])
def resolve_impact(req_id: int):
    """Mark a modified requirement's linked test mappings as re-verified."""
    conn = get_db()
    req = RequirementModel.get_by_id(conn, req_id)
    if not req:
        return render_template("404.html"), 404
    resolve_requirement_impact(conn, req_id)
    flash(f"Change impact cleared and confirmed mappings re-verified for {req['req_code']}.", "success")
    return redirect(url_for("requirements.list_requirements", project_id=req["project_id"]))


@requirement_bp.route("/requirements/<int:req_id>/delete", methods=["POST"])
def remove_requirement(req_id: int):
    """Delete a requirement."""
    conn = get_db()
    pid = delete_requirement(conn, req_id)
    if pid is None:
        return render_template("404.html"), 404
    flash("Requirement removed.", "warning")
    return redirect(url_for("requirements.list_requirements", project_id=pid))

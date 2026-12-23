"""Test case management, execution status tracking, and testing progress routes."""

from __future__ import annotations

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_db
from models.requirement_model import RequirementModel
from models.test_case_model import TestCaseModel
from routes import get_active_project_context
from services.test_case_service import (
    create_test_case,
    delete_or_archive_test_case,
    list_test_cases_with_links,
    update_execution_status,
    update_test_case,
)
from utils.validators import VALID_EXECUTION_STATUSES, validate_required_text

test_case_bp = Blueprint("test_cases", __name__)


def _render_tc_form(project, projects, requirements, suggested_code, preselected_req_id="", editing=None, form_data=None):
    return render_template(
        "add_test_case.html",
        project=project,
        projects=projects,
        requirements=requirements,
        execution_statuses=VALID_EXECUTION_STATUSES,
        suggested_code=suggested_code,
        preselected_req_id=preselected_req_id,
        editing=editing,
        form_data={} if form_data is None else form_data,
    )


@test_case_bp.route("/test-cases")
def list_test_cases():
    """Display active test cases with execution controls and mapped requirements."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "test_cases.html",
            project=None,
            projects=projects,
            test_cases=[],
            modules=[],
            execution_statuses=VALID_EXECUTION_STATUSES,
            filters={},
        )

    pid = int(project["id"])
    module = request.args.get("module", "")
    status = request.args.get("status", "")
    search = request.args.get("search", "")

    items = list_test_cases_with_links(
        conn, pid, module=module, execution_status=status, search=search
    )
    modules = TestCaseModel.modules_for_project(conn, pid)

    return render_template(
        "test_cases.html",
        project=project,
        projects=projects,
        test_cases=items,
        modules=modules,
        execution_statuses=VALID_EXECUTION_STATUSES,
        filters={"module": module, "status": status, "search": search},
    )


@test_case_bp.route("/test-cases/add", methods=["GET", "POST"])
def add_test_case():
    """Create a manual test case, optionally pre-linked to an uncovered requirement."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        flash("Create a project first before adding test cases.", "warning")
        return redirect(url_for("projects.create"))

    pid = int(project["id"])
    suggested_code = TestCaseModel.next_code(conn, pid)
    requirements = RequirementModel.list_by_project(conn, pid)
    preselected_req_id = request.args.get("req_id", "")

    if request.method == "POST":
        tc_code = request.form.get("tc_code", suggested_code)
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        steps = request.form.get("steps", "")
        expected_result = request.form.get("expected_result", "")
        module = request.form.get("module", "General")
        execution_status = request.form.get("execution_status", "Not Run")
        selected_req_ids = [
            int(rid) for rid in request.form.getlist("linked_req_ids") if rid.isdigit()
        ]

        ok, err = validate_required_text(title, "Test case title", min_len=3)
        if not ok:
            flash(err, "danger")
            return render_template(
                "add_test_case.html",
                project=project,
                projects=projects,
                requirements=requirements,
                execution_statuses=VALID_EXECUTION_STATUSES,
                suggested_code=suggested_code,
                preselected_req_id=preselected_req_id,
                editing=None,
                form_data=request.form,
            )

        try:
            create_test_case(
                conn,
                project_id=pid,
                tc_code=tc_code,
                title=title,
                description=description,
                steps=steps,
                expected_result=expected_result,
                module=module,
                execution_status=execution_status,
                linked_requirement_ids=selected_req_ids,
            )
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template(
                "add_test_case.html",
                project=project,
                projects=projects,
                requirements=requirements,
                execution_statuses=VALID_EXECUTION_STATUSES,
                suggested_code=suggested_code,
                preselected_req_id=preselected_req_id,
                editing=None,
                form_data=request.form,
            )

        flash(f"Test case {tc_code.upper()} saved.", "success")
        return redirect(url_for("test_cases.list_test_cases", project_id=pid))

    return render_template(
        "add_test_case.html",
        project=project,
        projects=projects,
        requirements=requirements,
        execution_statuses=VALID_EXECUTION_STATUSES,
        suggested_code=suggested_code,
        preselected_req_id=preselected_req_id,
        editing=None,
        form_data={},
    )


@test_case_bp.route("/test-cases/<int:tc_id>/edit", methods=["GET", "POST"])
def edit_test_case(tc_id: int):
    """Edit an existing test case."""
    conn = get_db()
    tc = TestCaseModel.get_by_id(conn, tc_id)
    if not tc:
        return render_template("404.html"), 404

    pid = int(tc["project_id"])
    project, projects = get_active_project_context(pid)
    requirements = RequirementModel.list_by_project(conn, pid)

    if request.method == "POST":
        tc_code = request.form.get("tc_code", tc["tc_code"])
        title = request.form.get("title", "")
        ok, err = validate_required_text(title, "Test case title", min_len=3)
        if not ok:
            flash(err, "danger")
            return render_template(
                "add_test_case.html",
                project=project,
                projects=projects,
                requirements=requirements,
                execution_statuses=VALID_EXECUTION_STATUSES,
                suggested_code=tc["tc_code"],
                preselected_req_id="",
                editing=tc,
                form_data=request.form,
            )

        update_test_case(
            conn,
            tc_id=tc_id,
            tc_code=tc_code,
            title=title,
            description=request.form.get("description", ""),
            steps=request.form.get("steps", ""),
            expected_result=request.form.get("expected_result", ""),
            module=request.form.get("module", "General"),
            execution_status=request.form.get("execution_status", "Not Run"),
            execution_notes=request.form.get("execution_notes", ""),
        )
        flash(f"Test case {tc_code.upper()} updated.", "success")
        return redirect(url_for("test_cases.list_test_cases", project_id=pid))

    return render_template(
        "add_test_case.html",
        project=project,
        projects=projects,
        requirements=requirements,
        execution_statuses=VALID_EXECUTION_STATUSES,
        suggested_code=tc["tc_code"],
        preselected_req_id="",
        editing=tc,
        form_data=tc,
    )


@test_case_bp.route("/test-cases/<int:tc_id>/status", methods=["POST"])
def change_execution_status(tc_id: int):
    """Update execution status inline (supports JSON fetch and standard form posts)."""
    conn = get_db()
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        status = payload.get("execution_status", "Not Run")
        notes = payload.get("execution_notes")
    else:
        status = request.form.get("execution_status", "Not Run")
        notes = request.form.get("execution_notes")

    updated = update_execution_status(conn, tc_id, status, notes)
    if not updated:
        if request.is_json:
            return jsonify({"ok": False, "error": "Test case not found"}), 404
        return render_template("404.html"), 404

    if request.is_json:
        summary = AnalysisEngine.build_project_summary(conn, int(updated["project_id"]))
        return jsonify({
            "ok": True,
            "test_case": updated,
            "execution": summary["execution"],
        })

    flash(f"{updated['tc_code']} marked as {updated['execution_status']}.", "success")
    return redirect(request.referrer or url_for("test_cases.list_test_cases", project_id=updated["project_id"]))


@test_case_bp.route("/test-cases/<int:tc_id>/delete", methods=["POST"])
def remove_test_case(tc_id: int):
    """Archive or delete a test case."""
    conn = get_db()
    archive_only = request.form.get("archive", "0") == "1"
    pid = delete_or_archive_test_case(conn, tc_id, archive_only=archive_only)
    if pid is None:
        return render_template("404.html"), 404
    flash("Test case archived." if archive_only else "Test case deleted.", "warning")
    return redirect(request.referrer or url_for("test_cases.list_test_cases", project_id=pid))


@test_case_bp.route("/testing-progress")
def testing_progress():
    """Render dedicated test execution progress and module readiness dashboard."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "testing_progress.html",
            project=None,
            projects=projects,
            summary=None,
            execution_statuses=VALID_EXECUTION_STATUSES,
        )

    summary = AnalysisEngine.build_project_summary(conn, int(project["id"]))
    return render_template(
        "testing_progress.html",
        project=project,
        projects=projects,
        summary=summary,
        execution_statuses=VALID_EXECUTION_STATUSES,
    )

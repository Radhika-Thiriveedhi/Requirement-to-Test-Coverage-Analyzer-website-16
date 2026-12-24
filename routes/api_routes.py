"""Read-only JSON REST endpoints for health, project summaries, coverage, and diagnostics."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_db
from models.project_model import ProjectModel
from models.requirement_model import RequirementModel
from models.test_case_model import TestCaseModel
from utils.helpers import audit_runtime_config

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _load_project_or_404(project_id: int):
    project = ProjectModel.get_by_id(get_db(), project_id)
    if project is None:
        return None, (jsonify({"ok": False, "error": "Project workspace not found."}), 404)
    return project, None


@api_bp.route("/health")
def api_health():
    """Return readiness telemetry, SQLite table count, and runtime security flags."""
    conn = get_db()
    cnt = int(conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0])
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    return jsonify(
        {
            "ok": True,
            "service": "testmap",
            "total_projects": cnt,
            "table_count": len(tables),
            "config_posture": audit_runtime_config(current_app.config),
        }
    )


@api_bp.route("/projects")
def api_list_projects():
    """Return all registered projects ordered by latest update."""
    items = ProjectModel.list_all(get_db())
    return jsonify({"ok": True, "count": len(items), "projects": items})


@api_bp.route("/projects/<int:project_id>/summary")
def api_project_summary(project_id: int):
    """Return full real-time coverage metrics, execution progress, and gap count."""
    project, err = _load_project_or_404(project_id)
    if err is not None:
        return err
    summary = AnalysisEngine.build_project_summary(get_db(), int(project["id"]))
    return jsonify(
        {
            "ok": True,
            "project": project,
            "metrics": summary["metrics"],
            "execution": summary["execution"],
            "open_duplicate_count": summary["open_duplicate_count"],
        }
    )


@api_bp.route("/projects/<int:project_id>/requirements")
def api_project_requirements(project_id: int):
    """List analyzed requirements filtered optionally by priority or category."""
    project, err = _load_project_or_404(project_id)
    if err is not None:
        return err
    summary = AnalysisEngine.build_project_summary(get_db(), int(project["id"]))
    reqs = summary["analyzed_requirements"]
    prio = request.args.get("priority", "").strip()
    if prio:
        reqs = [r for r in reqs if r["priority"].lower() == prio.lower()]
    return jsonify({"ok": True, "count": len(reqs), "requirements": reqs})


@api_bp.route("/projects/<int:project_id>/test-cases")
def api_project_test_cases(project_id: int):
    """List test cases for a project with optional execution_status filter."""
    project, err = _load_project_or_404(project_id)
    if err is not None:
        return err
    cases = TestCaseModel.list_by_project(get_db(), int(project["id"]))
    status = request.args.get("status", "").strip()
    if status:
        cases = [c for c in cases if c["execution_status"].lower() == status.lower()]
    return jsonify({"ok": True, "count": len(cases), "test_cases": cases})


@api_bp.route("/projects/<int:project_id>/gaps")
def api_project_gaps(project_id: int):
    """Return ranked uncovered requirement gaps for a workspace project."""
    project, err = _load_project_or_404(project_id)
    if err is not None:
        return err
    summary = AnalysisEngine.build_project_summary(get_db(), int(project["id"]))
    return jsonify({"ok": True, "count": len(summary["gaps"]), "gaps": summary["gaps"]})


@api_bp.route("/diagnostics")
def api_diagnostics():
    """Return active TF-IDF matching thresholds and project workspace count."""
    from analyzer.diagnostics import summarize_engine_configuration

    return jsonify({"ok": True, "diagnostics": summarize_engine_configuration(current_app.config)})


@api_bp.route("/analytics/coverage")
def api_workspace_coverage_analytics():
    """Return cross-project weighted coverage and exposure posture."""
    from analyzer.matrix_analytics import summarize_workspace_coverage_posture

    conn = get_db()
    projects = ProjectModel.list_all(conn)
    summaries = [AnalysisEngine.build_project_summary(conn, int(p["id"])) for p in projects]
    return jsonify({"ok": True, "coverage": summarize_workspace_coverage_posture(summaries)})


@api_bp.route("/projects/<int:project_id>/coverage-analytics")
def api_project_coverage_analytics(project_id: int):
    """Return single-project weighted coverage, gap density, and category backlog."""
    from analyzer.matrix_analytics import summarize_project_coverage_analytics

    project, err = _load_project_or_404(project_id)
    if err is not None:
        return err
    summary = AnalysisEngine.build_project_summary(get_db(), int(project["id"]))
    return jsonify({"ok": True, "coverage": summarize_project_coverage_analytics(summary)})


@api_bp.route("/analytics/suite-efficiency")
def api_workspace_efficiency():
    """Return cross-project suite execution readiness and release gate telemetry."""
    from analyzer.suite_efficiency import summarize_workspace_efficiency

    conn = get_db()
    projects = ProjectModel.list_all(conn)
    summaries = [AnalysisEngine.build_project_summary(conn, int(p["id"])) for p in projects]
    return jsonify({"ok": True, "efficiency": summarize_workspace_efficiency(summaries)})


@api_bp.route("/projects/<int:project_id>/efficiency-audit")
def api_project_efficiency_audit(project_id: int):
    """Return single-project suite efficiency, bloat ratio, and module readiness."""
    from analyzer.suite_efficiency import audit_project_suite_efficiency

    project, err = _load_project_or_404(project_id)
    if err is not None:
        return err
    summary = AnalysisEngine.build_project_summary(get_db(), int(project["id"]))
    return jsonify({"ok": True, "efficiency": audit_project_suite_efficiency(summary)})

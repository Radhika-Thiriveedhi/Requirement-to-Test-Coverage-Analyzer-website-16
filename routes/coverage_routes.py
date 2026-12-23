"""Coverage matrix, smart mapping confirmation, gap prioritization, duplicates, and version comparison."""

from __future__ import annotations

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_db
from models.analysis_model import AnalysisModel
from models.mapping_model import MappingModel
from routes import get_active_project_context
from services.mapping_service import (
    build_matrix_grid,
    confirm_high_confidence_suggestions,
    confirm_mapping,
    create_or_confirm_pair,
    delete_mapping,
    reject_mapping,
)

coverage_bp = Blueprint("coverage", __name__)


@coverage_bp.route("/coverage-matrix")
def coverage_matrix():
    """Interactive many-to-many traceability matrix and smart match review queue."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "coverage_matrix.html",
            project=None,
            projects=projects,
            summary=None,
            matrix=None,
            status_filter="",
            search="",
        )

    pid = int(project["id"])
    summary = AnalysisEngine.build_project_summary(conn, pid)

    status_filter = request.args.get("status", "").strip().lower()
    search = request.args.get("search", "").strip()

    reqs = summary["analyzed_requirements"]
    if status_filter:
        reqs = [r for r in reqs if r["coverage_status"] == status_filter]
    if search:
        q = search.lower()
        reqs = [
            r
            for r in reqs
            if q in r["req_code"].lower()
            or q in r["title"].lower()
            or q in r["category"].lower()
        ]

    matrix = build_matrix_grid(reqs, summary["test_cases"], summary["mappings"])
    return render_template(
        "coverage_matrix.html",
        project=project,
        projects=projects,
        summary=summary,
        matrix=matrix,
        status_filter=status_filter,
        search=search,
    )


@coverage_bp.route("/coverage/analyze", methods=["POST"])
def run_analysis():
    """Run full smart matching, duplicate detection, and coverage calculation."""
    conn = get_db()
    project, _ = get_active_project_context()
    if not project:
        flash("Create or select a project before running analysis.", "warning")
        return redirect(url_for("projects.create"))

    pid = int(project["id"])
    save_snap = request.form.get("save_snapshot", "0") == "1"
    report = AnalysisEngine.run_full_analysis(
        conn,
        project_id=pid,
        match_threshold=current_app.config["MATCH_SUGGESTION_THRESHOLD"],
        duplicate_threshold=current_app.config["DUPLICATE_THRESHOLD"],
        save_snapshot=save_snap,
    )
    flash(
        f"Analysis complete: {report['metrics']['coverage_percentage']}% confirmed coverage "
        f"({len(report['pending_suggestions'])} suggestion(s) awaiting confirmation, "
        f"{report['open_duplicate_count']} duplicate pair(s) flagged).",
        "success",
    )
    return redirect(request.referrer or url_for("coverage.coverage_matrix", project_id=pid))


@coverage_bp.route("/coverage/mapping/confirm", methods=["POST"])
def confirm_mapping_action():
    """Confirm a suggested or needs_review mapping (form or JSON)."""
    conn = get_db()
    data = request.get_json(silent=True) if request.is_json else request.form
    mapping_id = int(data.get("mapping_id", 0) or 0)
    note = str(data.get("note", ""))

    updated = confirm_mapping(conn, mapping_id, note)
    if not updated:
        if request.is_json:
            return jsonify({"ok": False, "error": "Mapping not found"}), 404
        return render_template("404.html"), 404

    if request.is_json:
        summary = AnalysisEngine.build_project_summary(conn, int(updated["project_id"]))
        return jsonify({"ok": True, "mapping": updated, "metrics": summary["metrics"]})

    flash("Mapping confirmed as verified coverage.", "success")
    return redirect(request.referrer or url_for("coverage.coverage_matrix", project_id=updated["project_id"]))


@coverage_bp.route("/coverage/mapping/reject", methods=["POST"])
def reject_mapping_action():
    """Reject a false-positive suggestion (form or JSON)."""
    conn = get_db()
    data = request.get_json(silent=True) if request.is_json else request.form
    mapping_id = int(data.get("mapping_id", 0) or 0)
    note = str(data.get("note", ""))

    updated = reject_mapping(conn, mapping_id, note)
    if not updated:
        if request.is_json:
            return jsonify({"ok": False, "error": "Mapping not found"}), 404
        return render_template("404.html"), 404

    if request.is_json:
        summary = AnalysisEngine.build_project_summary(conn, int(updated["project_id"]))
        return jsonify({"ok": True, "mapping": updated, "metrics": summary["metrics"]})

    flash("Suggestion rejected and suppressed from future auto-runs.", "info")
    return redirect(request.referrer or url_for("coverage.coverage_matrix", project_id=updated["project_id"]))


@coverage_bp.route("/coverage/mapping/create", methods=["POST"])
def create_manual_mapping():
    """Manually link a requirement and test case (many-to-many)."""
    conn = get_db()
    data = request.get_json(silent=True) if request.is_json else request.form
    project_id = int(data.get("project_id", 0) or 0)
    requirement_id = int(data.get("requirement_id", 0) or 0)
    test_case_id = int(data.get("test_case_id", 0) or 0)
    note = str(data.get("note", ""))

    if not project_id:
        project, _ = get_active_project_context()
        project_id = int(project["id"]) if project else 0

    try:
        mapping_id = create_or_confirm_pair(
            conn, project_id, requirement_id, test_case_id, mapping_type="confirmed", note=note
        )
    except ValueError as exc:
        if request.is_json:
            return jsonify({"ok": False, "error": str(exc)}), 400
        flash(str(exc), "danger")
        return redirect(request.referrer or url_for("coverage.coverage_matrix"))

    if request.is_json:
        summary = AnalysisEngine.build_project_summary(conn, project_id)
        return jsonify({
            "ok": True,
            "mapping": MappingModel.get_by_id(conn, mapping_id),
            "metrics": summary["metrics"],
        })

    flash("Manual traceability link confirmed.", "success")
    return redirect(request.referrer or url_for("coverage.coverage_matrix", project_id=project_id))


@coverage_bp.route("/coverage/mapping/delete", methods=["POST"])
def remove_mapping():
    """Delete a mapping link."""
    conn = get_db()
    data = request.get_json(silent=True) if request.is_json else request.form
    mapping_id = int(data.get("mapping_id", 0) or 0)
    pid = delete_mapping(conn, mapping_id)
    if pid is None:
        if request.is_json:
            return jsonify({"ok": False, "error": "Mapping not found"}), 404
        return render_template("404.html"), 404

    if request.is_json:
        summary = AnalysisEngine.build_project_summary(conn, pid)
        return jsonify({"ok": True, "metrics": summary["metrics"]})

    flash("Traceability link removed.", "warning")
    return redirect(request.referrer or url_for("coverage.coverage_matrix", project_id=pid))


@coverage_bp.route("/coverage/confirm-high-confidence", methods=["POST"])
def batch_confirm():
    """Confirm all suggested mappings meeting the high-confidence threshold."""
    conn = get_db()
    project, _ = get_active_project_context()
    if not project:
        return redirect(url_for("projects.list_all_projects"))
    pid = int(project["id"])
    threshold = current_app.config["MATCH_HIGH_CONFIDENCE_THRESHOLD"]
    count = confirm_high_confidence_suggestions(conn, pid, min_score=threshold)
    flash(
        f"Confirmed {count} high-confidence (>= {int(threshold * 100)}%) suggestion(s)."
        if count
        else "No high-confidence suggestions pending confirmation.",
        "success" if count else "info",
    )
    return redirect(request.referrer or url_for("coverage.coverage_matrix", project_id=pid))


@coverage_bp.route("/coverage-analysis")
def coverage_analysis():
    """Render detailed coverage statistics, change impact queue, orphan tests, and version comparison."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "coverage_analysis.html",
            project=None,
            projects=projects,
            summary=None,
            snapshots=[],
            comparison=None,
            snap_a_id=None,
            snap_b_id=None,
        )

    pid = int(project["id"])
    summary = AnalysisEngine.build_project_summary(conn, pid)
    snapshots = AnalysisModel.list_snapshots(conn, pid)

    snap_a_id = request.args.get("snap_a", type=int)
    snap_b_id = request.args.get("snap_b", type=int)
    if (not snap_a_id or not snap_b_id) and len(snapshots) >= 2:
        snap_b_id = int(snapshots[0]["id"])
        snap_a_id = int(snapshots[1]["id"])

    comparison = None
    if snap_a_id and snap_b_id:
        snap_a = AnalysisModel.get_snapshot(conn, snap_a_id)
        snap_b = AnalysisModel.get_snapshot(conn, snap_b_id)
        if snap_a and snap_b:
            comparison = AnalysisEngine.compare_snapshots(snap_a, snap_b)

    return render_template(
        "coverage_analysis.html",
        project=project,
        projects=projects,
        summary=summary,
        snapshots=snapshots,
        comparison=comparison,
        snap_a_id=snap_a_id,
        snap_b_id=snap_b_id,
    )


@coverage_bp.route("/uncovered-requirements")
def uncovered_requirements():
    """Prioritized list of uncovered and unconfirmed requirements ranked by risk score."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "uncovered_requirements.html",
            project=None,
            projects=projects,
            summary=None,
            gaps=[],
            priority_filter="",
        )

    pid = int(project["id"])
    summary = AnalysisEngine.build_project_summary(conn, pid)
    priority_filter = request.args.get("priority", "").strip()
    gaps = summary["gaps"]
    if priority_filter:
        gaps = [g for g in gaps if g["priority"].lower() == priority_filter.lower()]

    return render_template(
        "uncovered_requirements.html",
        project=project,
        projects=projects,
        summary=summary,
        gaps=gaps,
        priority_filter=priority_filter,
    )


@coverage_bp.route("/duplicate-tests")
def duplicate_tests():
    """Side-by-side duplicate and overlapping test case review."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "duplicate_tests.html",
            project=None,
            projects=projects,
            summary=None,
            duplicates=[],
        )

    pid = int(project["id"])
    summary = AnalysisEngine.build_project_summary(conn, pid)
    return render_template(
        "duplicate_tests.html",
        project=project,
        projects=projects,
        summary=summary,
        duplicates=summary["duplicates"],
    )


@coverage_bp.route("/duplicate-tests/<int:dup_id>/dismiss", methods=["POST"])
def toggle_duplicate_status(dup_id: int):
    """Dismiss a flagged duplicate pair as intentional variant or reopen it."""
    conn = get_db()
    new_status = request.form.get("status", "dismissed")
    if new_status not in ("open", "dismissed", "resolved"):
        new_status = "dismissed"
    AnalysisModel.update_duplicate_status(conn, dup_id, new_status)
    flash(f"Duplicate pair marked as {new_status}.", "info")
    return redirect(request.referrer or url_for("coverage.duplicate_tests"))


@coverage_bp.route("/api/coverage/charts")
def coverage_charts_api():
    """Return structured JSON for Chart.js visualizations across TestMap."""
    conn = get_db()
    project, _ = get_active_project_context()
    if not project:
        return jsonify({"ok": False, "error": "No active project"}), 404

    pid = int(project["id"])
    summary = AnalysisEngine.build_project_summary(conn, pid)
    snapshots = AnalysisModel.list_snapshots(conn, pid)

    return jsonify({
        "ok": True,
        "coverage_status": summary["status_counts"],
        "by_category": summary["metrics"]["by_category"],
        "by_priority": summary["metrics"]["by_priority"],
        "execution": {
            "Passed": summary["execution"]["passed_count"],
            "Failed": summary["execution"]["failed_count"],
            "Blocked": summary["execution"]["blocked_count"],
            "Not Run": summary["execution"]["not_run_count"],
            "by_module": summary["execution"]["by_module"],
        },
        "snapshot_trend": [
            {
                "label": s["snapshot_label"],
                "coverage": s["coverage_percentage"],
                "potential": s["potential_coverage_percentage"],
                "pass_rate": s["execution_pass_rate"],
            }
            for s in reversed(snapshots[:8])
        ],
    })

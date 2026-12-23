"""Report generation and download routes for PDF, Excel, and CSV coverage reports."""

from __future__ import annotations

from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from analyzer.analysis_engine import AnalysisEngine
from database.db import get_db
from models.analysis_model import AnalysisModel
from routes import get_active_project_context
from services.report_service import (
    generate_csv_report,
    generate_excel_report,
    generate_pdf_report,
)

report_bp = Blueprint("reports", __name__)


@report_bp.route("/reports")
def reports_hub():
    """Display report export options and generated report history."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        return render_template(
            "reports.html",
            project=None,
            projects=projects,
            summary=None,
            reports=[],
        )

    pid = int(project["id"])
    summary = AnalysisEngine.build_project_summary(conn, pid)
    reports = AnalysisModel.list_reports(conn, pid)
    return render_template(
        "reports.html",
        project=project,
        projects=projects,
        summary=summary,
        reports=reports,
    )


@report_bp.route("/reports/generate", methods=["POST"])
def generate_report():
    """Generate a PDF, Excel, or CSV coverage report and optionally download immediately."""
    conn = get_db()
    project, _ = get_active_project_context()
    if not project:
        flash("Create or select a project before generating reports.", "warning")
        return redirect(url_for("projects.create"))

    pid = int(project["id"])
    report_format = request.form.get("format", "pdf").strip().lower()
    reports_dir = current_app.config["REPORTS_FOLDER"]

    try:
        if report_format == "pdf":
            result = generate_pdf_report(conn, pid, reports_dir)
        elif report_format in ("excel", "xlsx"):
            result = generate_excel_report(conn, pid, reports_dir)
        elif report_format == "csv_gaps":
            result = generate_csv_report(conn, pid, reports_dir, scope="gaps")
        else:
            result = generate_csv_report(conn, pid, reports_dir, scope="matrix")
    except Exception as exc:
        flash(f"Failed to generate report: {exc}", "danger")
        return redirect(url_for("reports.reports_hub", project_id=pid))

    if request.form.get("download_now", "0") == "1":
        return send_file(result["path"], as_attachment=True, download_name=result["filename"])

    flash(f"Generated report '{result['filename']}'.", "success")
    return redirect(url_for("reports.reports_hub", project_id=pid))


@report_bp.route("/reports/download/<int:report_id>")
def download_report(report_id: int):
    """Securely download a previously generated report file."""
    conn = get_db()
    report = AnalysisModel.get_report(conn, report_id)
    if not report:
        return render_template("404.html"), 404

    reports_root = Path(current_app.config["REPORTS_FOLDER"]).resolve()
    target = (reports_root / report["filename"]).resolve()
    # Prevent path traversal
    if reports_root not in target.parents or not target.exists():
        flash("Report file is no longer present on disk. Generate a fresh copy.", "warning")
        return redirect(url_for("reports.reports_hub", project_id=report["project_id"]))

    return send_file(target, as_attachment=True, download_name=report["filename"])

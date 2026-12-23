"""File upload and document ingestion routes for requirements and test cases."""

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
from routes import get_active_project_context
from services.requirement_service import import_requirements_from_file
from services.test_case_service import import_test_cases_from_file
from utils.file_handler import is_allowed_extension, save_uploaded_file

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/upload", methods=["GET", "POST"])
def upload_requirements():
    """Upload requirement documents and/or test case suites for automated extraction."""
    conn = get_db()
    project, projects = get_active_project_context()
    if not project:
        flash("Create a project first before uploading documents.", "warning")
        return redirect(url_for("projects.create"))

    pid = int(project["id"])
    sample_files = [
        {
            "name": "sample_requirements.csv",
            "label": "Sample Requirements CSV (REQ-01..REQ-05)",
            "kind": "Requirements",
        },
        {
            "name": "sample_test_cases.csv",
            "label": "Sample Test Cases CSV (TC-01..TC-04)",
            "kind": "Test Cases",
        },
        {
            "name": "sample_project_requirements.txt",
            "label": "Sample Spec Document (.txt)",
            "kind": "Requirements",
        },
    ]

    if request.method == "POST":
        req_file = request.files.get("requirements_file")
        tc_file = request.files.get("test_cases_file")

        has_req = bool(req_file and req_file.filename)
        has_tc = bool(tc_file and tc_file.filename)
        if not has_req and not has_tc:
            flash("Select at least one requirements document or test case file to upload.", "warning")
            return redirect(url_for("upload.upload_requirements", project_id=pid))

        upload_dir = current_app.config["UPLOAD_FOLDER"]
        messages: list[str] = []

        try:
            if has_req and req_file:
                if not is_allowed_extension(
                    req_file.filename or "", current_app.config["ALLOWED_REQUIREMENT_EXTENSIONS"]
                ):
                    flash(
                        "Unsupported requirements file type. Allowed: PDF, DOCX, CSV, XLSX, XLS, TXT, MD.",
                        "danger",
                    )
                    return redirect(url_for("upload.upload_requirements", project_id=pid))
                saved_req_path, orig_req = save_uploaded_file(req_file, upload_dir)
                req_stats = import_requirements_from_file(conn, pid, saved_req_path)
                messages.append(
                    f"Extracted {req_stats['extracted']} requirement(s) from {orig_req} "
                    f"({req_stats['imported']} new, {req_stats['updated']} updated)."
                )

            if has_tc and tc_file:
                if not is_allowed_extension(
                    tc_file.filename or "", current_app.config["ALLOWED_TEST_CASE_EXTENSIONS"]
                ):
                    flash(
                        "Unsupported test case file type. Allowed: CSV, XLSX, XLS, DOCX, PDF, TXT.",
                        "danger",
                    )
                    return redirect(url_for("upload.upload_requirements", project_id=pid))
                saved_tc_path, orig_tc = save_uploaded_file(tc_file, upload_dir)
                tc_stats = import_test_cases_from_file(conn, pid, saved_tc_path)
                messages.append(
                    f"Parsed {tc_stats['parsed']} test case(s) from {orig_tc} "
                    f"({tc_stats['imported']} new, {tc_stats['updated']} updated)."
                )

            AnalysisEngine.run_full_analysis(
                conn, pid, save_snapshot=True, snapshot_label=f"{project['version']} Upload Sync"
            )
            flash(" ".join(messages) + " Smart matching & coverage analysis updated.", "success")
            return redirect(url_for("coverage.coverage_matrix", project_id=pid))
        except Exception as exc:
            flash(f"Could not parse uploaded file: {exc}", "danger")
            return redirect(url_for("upload.upload_requirements", project_id=pid))

    return render_template(
        "upload_requirements.html",
        project=project,
        projects=projects,
        sample_files=sample_files,
    )


@upload_bp.route("/upload/sample/<filename>")
def download_sample_file(filename: str):
    """Allow users to download bundled sample files for inspection or re-upload."""
    allowed = {
        "sample_requirements.csv",
        "sample_test_cases.csv",
        "sample_project_requirements.txt",
    }
    if filename not in allowed:
        return render_template("404.html"), 404
    sample_path = Path(current_app.config["SAMPLE_DATA_DIR"]) / filename
    if not sample_path.exists():
        return render_template("404.html"), 404
    return send_file(sample_path, as_attachment=True, download_name=filename)


@upload_bp.route("/upload/import-sample", methods=["POST"])
def import_sample_into_project():
    """Import bundled sample CSVs directly into the active project for quick evaluation."""
    conn = get_db()
    project, _ = get_active_project_context()
    if not project:
        flash("Create or select a project first.", "warning")
        return redirect(url_for("projects.create"))

    pid = int(project["id"])
    sample_dir = Path(current_app.config["SAMPLE_DATA_DIR"])
    req_stats = import_requirements_from_file(conn, pid, sample_dir / "sample_requirements.csv")
    tc_stats = import_test_cases_from_file(conn, pid, sample_dir / "sample_test_cases.csv")
    AnalysisEngine.run_full_analysis(
        conn, pid, save_snapshot=True, snapshot_label="Sample CSV Import"
    )
    flash(
        f"Imported {req_stats['extracted']} sample requirements and {tc_stats['parsed']} sample test cases. "
        "Review suggested matches in the Coverage Matrix.",
        "success",
    )
    return redirect(url_for("coverage.coverage_matrix", project_id=pid))

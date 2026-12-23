"""Report generation services for PDF (ReportLab), Excel (OpenPyXL), and CSV exports."""

from __future__ import annotations

import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from analyzer.analysis_engine import AnalysisEngine
from models.analysis_model import AnalysisModel
from utils.file_handler import ensure_directory, safe_file_size

# Warm editorial zero-blue palette for PDF exports
INK = colors.HexColor("#1F1D1A")
CHARCOAL = colors.HexColor("#3E3A34")
STONE = colors.HexColor("#E8E3D9")
CREAM = colors.HexColor("#FBF9F5")
SAGE = colors.HexColor("#3A5A40")
SAGE_SOFT = colors.HexColor("#EBF2EC")
TERRACOTTA = colors.HexColor("#B84A27")
CRIMSON = colors.HexColor("#9E2A2B")
AMBER = colors.HexColor("#B4690E")


def _timestamp_slug() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def _pdf_grid_table_style(header_bg, stripe_bg=CREAM, valign_top: bool = True) -> TableStyle:
    """Shared ReportLab table layout for executive PDF gaps and duplicate tables."""
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, stripe_bg]),
        ("GRID", (0, 0), (-1, -1), 0.4, STONE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if valign_top:
        cmds.append(("VALIGN", (0, 0), (-1, -1), "TOP"))
    return TableStyle(cmds)


def generate_pdf_report(
    conn: sqlite3.Connection,
    project_id: int,
    reports_dir: str | Path,
) -> dict[str, Any]:
    """Generate a formatted multi-section TestMap coverage & traceability PDF report."""
    summary = AnalysisEngine.build_project_summary(conn, project_id)
    project = summary["project"]
    if not project:
        raise ValueError(f"Project {project_id} not found.")

    ensure_directory(reports_dir)
    filename = f"TestMap_Coverage_{project['code']}_{_timestamp_slug()}.pdf"
    output_path = Path(reports_dir) / filename

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"TestMap Coverage Report - {project['name']}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TMTitle", parent=styles["Heading1"], fontSize=18, textColor=INK, spaceAfter=4
    )
    sub_style = ParagraphStyle(
        "TMSub", parent=styles["Normal"], fontSize=9.5, textColor=CHARCOAL, spaceAfter=12
    )
    h2_style = ParagraphStyle(
        "TMH2", parent=styles["Heading2"], fontSize=12.5, textColor=TERRACOTTA, spaceBefore=12, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "TMBody", parent=styles["Normal"], fontSize=8.5, textColor=INK, leading=11
    )

    metrics = summary["metrics"]
    exec_stats = summary["execution"]

    story: list[Any] = [
        Paragraph(f"TestMap Coverage Report: {project['name']}", title_style),
        Paragraph(
            f"Project Code: <b>{project['code']}</b> &nbsp;|&nbsp; Version: <b>{project['version']}</b> "
            f"&nbsp;|&nbsp; Owner: {project['owner']} &nbsp;|&nbsp; Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            sub_style,
        ),
    ]

    # 1. Executive KPI Summary Table
    story.append(Paragraph("1. Executive Coverage & Execution Summary", h2_style))
    kpi_data = [
        ["Confirmed Coverage", "Potential Coverage", "Total Requirements", "Covered / Uncovered", "Total Test Cases", "Pass Rate"],
        [
            f"{metrics['coverage_percentage']}%",
            f"{metrics['potential_coverage_percentage']}%",
            str(metrics["total_requirements"]),
            f"{metrics['covered_requirements']} / {metrics['uncovered_requirements']}",
            str(exec_stats["total_test_cases"]),
            f"{exec_stats['execution_pass_rate']}%",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.15 * inch] * 6)
    kpi_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CHARCOAL),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("BACKGROUND", (0, 1), (-1, 1), CREAM),
            ("TEXTCOLOR", (0, 1), (-1, 1), INK),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, STONE),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.extend([kpi_table, Spacer(1, 10)])

    # 2. Category Coverage Breakdown
    story.append(Paragraph("2. Category-Wise Coverage Breakdown", h2_style))
    cat_rows = [["Category", "Total", "Covered", "Suggested", "Needs Review", "Uncovered", "Coverage %"]]
    for cat in metrics["by_category"]:
        cat_rows.append([
            cat["category"],
            str(cat["total"]),
            str(cat["covered"]),
            str(cat["suggested"]),
            str(cat["needs_review"]),
            str(cat["uncovered"]),
            f"{cat['coverage_pct']}%",
        ])
    if len(cat_rows) == 1:
        cat_rows.append(["No requirements loaded", "0", "0", "0", "0", "0", "0.0%"])
    cat_table = Table(cat_rows, colWidths=[1.9 * inch, 0.7 * inch, 0.75 * inch, 0.85 * inch, 0.95 * inch, 0.85 * inch, 0.9 * inch])
    cat_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), SAGE),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM]),
            ("GRID", (0, 0), (-1, -1), 0.4, STONE),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.extend([cat_table, Spacer(1, 10)])

    # 3. Prioritized Uncovered Gaps
    story.append(Paragraph("3. Prioritized Uncovered & Unconfirmed Gaps", h2_style))
    gap_rows = [["Req ID", "Priority", "Status", "Risk Score", "Requirement & Recommended Action"]]
    for g in summary["gaps"][:25]:
        gap_rows.append([
            g["req_code"],
            g["priority"],
            g["coverage_status"].replace("_", " ").title(),
            str(g["gap_score"]),
            Paragraph(f"<b>{g['title']}</b><br/>{g['recommended_action']}", body_style),
        ])
    if len(gap_rows) == 1:
        gap_rows.append(["—", "—", "All Covered", "0", "No uncovered requirements remaining."])
    gap_table = Table(gap_rows, colWidths=[0.8 * inch, 0.75 * inch, 0.95 * inch, 0.75 * inch, 3.65 * inch])
    gap_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CRIMSON),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM]),
            ("GRID", (0, 0), (-1, -1), 0.4, STONE),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.extend([gap_table, Spacer(1, 10)])

    # 4. Traceability Matrix
    story.append(Paragraph("4. Requirement-to-Test Traceability Matrix", h2_style))
    matrix_rows = [["Req ID", "Requirement", "Coverage", "Linked Test Cases"]]
    for req in summary["analyzed_requirements"]:
        linked = []
        for m in req["confirmed_mappings"]:
            linked.append(f"{m['tc_code']} (Confirmed)")
        for m in req["needs_review_mappings"]:
            linked.append(f"{m['tc_code']} (Needs Review)")
        for m in req["suggested_mappings"]:
            linked.append(f"{m['tc_code']} (Suggested {int(m['similarity_score'] * 100)}%)")
        linked_str = ", ".join(linked) if linked else "—"
        matrix_rows.append([
            req["req_code"],
            Paragraph(req["title"], body_style),
            req["coverage_status"].replace("_", " ").title(),
            Paragraph(linked_str, body_style),
        ])
    if len(matrix_rows) == 1:
        matrix_rows.append(["—", "No requirements", "—", "—"])
    matrix_table = Table(matrix_rows, colWidths=[0.85 * inch, 2.35 * inch, 1.05 * inch, 2.65 * inch])
    matrix_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CHARCOAL),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SAGE_SOFT]),
            ("GRID", (0, 0), (-1, -1), 0.4, STONE),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(matrix_table)

    # 5. Duplicate Test Findings
    if summary["duplicates"]:
        story.append(Spacer(1, 10))
        story.append(Paragraph("5. Duplicate & Overlapping Test Cases", h2_style))
        dup_rows = [["Test Case A", "Test Case B", "Similarity", "Level", "Status"]]
        for d in summary["duplicates"]:
            dup_rows.append([
                f"{d['tc_a_code']} - {d['tc_a_title'][:28]}",
                f"{d['tc_b_code']} - {d['tc_b_title'][:28]}",
                f"{int(d['similarity_score'] * 100)}%",
                d["duplicate_level"],
                d["status"].title(),
            ])
        dup_table = Table(dup_rows, colWidths=[2.0 * inch, 2.0 * inch, 0.85 * inch, 1.2 * inch, 0.85 * inch])
        dup_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), AMBER),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM]),
                ("GRID", (0, 0), (-1, -1), 0.4, STONE),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ])
        )
        story.append(dup_table)

    doc.build(story)
    file_size = safe_file_size(output_path)
    report_id = AnalysisModel.log_report(conn, project_id, "PDF", filename, file_size)
    return {"id": report_id, "filename": filename, "path": output_path, "file_size": file_size}


def generate_excel_report(
    conn: sqlite3.Connection,
    project_id: int,
    reports_dir: str | Path,
) -> dict[str, Any]:
    """Generate a multi-sheet Excel coverage workbook using pandas + openpyxl."""
    summary = AnalysisEngine.build_project_summary(conn, project_id)
    project = summary["project"]
    if not project:
        raise ValueError(f"Project {project_id} not found.")

    ensure_directory(reports_dir)
    filename = f"TestMap_Coverage_{project['code']}_{_timestamp_slug()}.xlsx"
    output_path = Path(reports_dir) / filename

    metrics = summary["metrics"]
    exec_stats = summary["execution"]

    summary_df = pd.DataFrame([
        {"Metric": "Project Name", "Value": project["name"]},
        {"Metric": "Project Code", "Value": project["code"]},
        {"Metric": "Version", "Value": project["version"]},
        {"Metric": "Confirmed Coverage %", "Value": f"{metrics['coverage_percentage']}%"},
        {"Metric": "Potential Coverage %", "Value": f"{metrics['potential_coverage_percentage']}%"},
        {"Metric": "Total Requirements", "Value": metrics["total_requirements"]},
        {"Metric": "Covered Requirements", "Value": metrics["covered_requirements"]},
        {"Metric": "Uncovered / Unconfirmed Requirements", "Value": metrics["uncovered_requirements"]},
        {"Metric": "Needs Review (Changed Req)", "Value": metrics["needs_review_requirements"]},
        {"Metric": "Total Test Cases", "Value": exec_stats["total_test_cases"]},
        {"Metric": "Execution Progress %", "Value": f"{exec_stats['execution_progress_rate']}%"},
        {"Metric": "Execution Pass Rate %", "Value": f"{exec_stats['execution_pass_rate']}%"},
        {"Metric": "Open Duplicate Test Pairs", "Value": summary["open_duplicate_count"]},
    ])

    matrix_rows = []
    for req in summary["analyzed_requirements"]:
        confirmed = ", ".join(m["tc_code"] for m in req["confirmed_mappings"]) or "—"
        suggested = ", ".join(f"{m['tc_code']} ({int(m['similarity_score']*100)}%)" for m in req["suggested_mappings"]) or "—"
        review = ", ".join(m["tc_code"] for m in req["needs_review_mappings"]) or "—"
        matrix_rows.append({
            "Requirement ID": req["req_code"],
            "Title": req["title"],
            "Category": req["category"],
            "Priority": req["priority"],
            "Coverage Status": req["coverage_status"],
            "Verification State": req["verification_state"],
            "Confirmed Tests": confirmed,
            "Suggested Tests": suggested,
            "Needs Review Tests": review,
        })
    matrix_df = pd.DataFrame(matrix_rows)

    req_df = pd.DataFrame([
        {
            "Req ID": r["req_code"],
            "Title": r["title"],
            "Description": r["description"],
            "Category": r["category"],
            "Priority": r["priority"],
            "Version": f"v{r['version']}",
            "Source File": r["source_file"],
        }
        for r in summary["requirements"]
    ])

    tc_df = pd.DataFrame([
        {
            "Test ID": tc["tc_code"],
            "Title": tc["title"],
            "Description": tc["description"],
            "Steps": tc["steps"],
            "Expected Result": tc["expected_result"],
            "Module": tc["module"],
            "Execution Status": tc["execution_status"],
        }
        for tc in summary["test_cases"]
    ])

    gap_df = pd.DataFrame([
        {
            "Req ID": g["req_code"],
            "Title": g["title"],
            "Priority": g["priority"],
            "Status": g["coverage_status"],
            "Gap Risk Score": g["gap_score"],
            "Tier": g["gap_tier"],
            "Recommended Action": g["recommended_action"],
        }
        for g in summary["gaps"]
    ])

    dup_df = pd.DataFrame([
        {
            "Test A": f"{d['tc_a_code']} - {d['tc_a_title']}",
            "Test B": f"{d['tc_b_code']} - {d['tc_b_title']}",
            "Similarity %": round(float(d["similarity_score"]) * 100, 1),
            "Duplicate Level": d["duplicate_level"],
            "Shared Terms": d["shared_terms"],
            "Status": d["status"],
        }
        for d in summary["duplicates"]
    ])

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Summary", index=False)
        matrix_df.to_excel(writer, sheet_name="Traceability Matrix", index=False)
        req_df.to_excel(writer, sheet_name="Requirements", index=False)
        tc_df.to_excel(writer, sheet_name="Test Cases", index=False)
        gap_df.to_excel(writer, sheet_name="Uncovered Gaps", index=False)
        dup_df.to_excel(writer, sheet_name="Duplicate Tests", index=False)

        for sheet in writer.sheets.values():
            for col in sheet.columns:
                max_len = max((len(str(cell.value or "")) for cell in col), default=12)
                sheet.column_dimensions[col[0].column_letter].width = min(max(max_len + 3, 14), 52)

    file_size = safe_file_size(output_path)
    report_id = AnalysisModel.log_report(conn, project_id, "Excel", filename, file_size)
    return {"id": report_id, "filename": filename, "path": output_path, "file_size": file_size}


def generate_csv_report(
    conn: sqlite3.Connection,
    project_id: int,
    reports_dir: str | Path,
    scope: str = "matrix",
) -> dict[str, Any]:
    """Generate a UTF-8 CSV export for the traceability matrix or uncovered gaps."""
    summary = AnalysisEngine.build_project_summary(conn, project_id)
    project = summary["project"]
    if not project:
        raise ValueError(f"Project {project_id} not found.")

    ensure_directory(reports_dir)
    suffix = "Gaps" if scope == "gaps" else "Matrix"
    filename = f"TestMap_{suffix}_{project['code']}_{_timestamp_slug()}.csv"
    output_path = Path(reports_dir) / filename

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if scope == "gaps":
            writer.writerow(["Req ID", "Title", "Category", "Priority", "Coverage Status", "Gap Score", "Recommended Action"])
            for g in summary["gaps"]:
                writer.writerow([
                    g["req_code"], g["title"], g["category"], g["priority"],
                    g["coverage_status"], g["gap_score"], g["recommended_action"],
                ])
        else:
            writer.writerow(["Req ID", "Requirement", "Category", "Priority", "Coverage Status", "Confirmed Tests", "Suggested Tests"])
            for req in summary["analyzed_requirements"]:
                confirmed = "; ".join(m["tc_code"] for m in req["confirmed_mappings"]) or "—"
                suggested = "; ".join(f"{m['tc_code']} ({int(m['similarity_score']*100)}%)" for m in req["suggested_mappings"]) or "—"
                writer.writerow([
                    req["req_code"], req["title"], req["category"], req["priority"],
                    req["coverage_status"], confirmed, suggested,
                ])

    file_size = safe_file_size(output_path)
    report_id = AnalysisModel.log_report(conn, project_id, "CSV", filename, file_size)
    return {"id": report_id, "filename": filename, "path": output_path, "file_size": file_size}

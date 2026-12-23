"""Unified orchestration engine combining matching, coverage, duplicates, gaps, and comparison."""

from __future__ import annotations

import sqlite3
from typing import Any

from analyzer.coverage_analyzer import analyze_coverage
from analyzer.coverage_calculator import calculate_coverage_metrics
from analyzer.duplicate_detector import detect_duplicate_tests
from analyzer.gap_detector import detect_coverage_gaps
from analyzer.progress_tracker import track_execution_progress
from analyzer.test_case_matcher import match_requirements_to_tests
from models.analysis_model import AnalysisModel
from models.mapping_model import MappingModel
from models.project_model import ProjectModel
from models.requirement_model import RequirementModel
from models.test_case_model import TestCaseModel


class AnalysisEngine:
    """Runs and aggregates end-to-end TestMap coverage intelligence for a project."""

    @staticmethod
    def run_full_analysis(
        conn: sqlite3.Connection,
        project_id: int,
        match_threshold: float = 0.28,
        duplicate_threshold: float = 0.60,
        save_snapshot: bool = True,
        snapshot_label: str = "",
    ) -> dict[str, Any]:
        """Run smart matching + duplicate detection, persist findings, and compute full metrics."""
        project = ProjectModel.get_by_id(conn, project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found.")

        requirements = RequirementModel.list_by_project(conn, project_id)
        test_cases = TestCaseModel.list_by_project(conn, project_id)

        # Refresh auto-suggestions while preserving confirmed, rejected, and needs_review records
        MappingModel.delete_stale_suggestions(conn, project_id)
        suggestions = match_requirements_to_tests(
            requirements, test_cases, threshold=match_threshold
        )
        for s in suggestions:
            MappingModel.upsert_mapping(
                conn,
                project_id=project_id,
                requirement_id=s["requirement_id"],
                test_case_id=s["test_case_id"],
                mapping_type="suggested",
                source="auto",
                similarity_score=s["similarity_score"],
                match_reason=s["match_reason"],
                matched_terms=s["matched_terms"],
                preserve_manual_decision=True,
            )

        # Refresh duplicate pairs while respecting dismissed statuses
        dup_pairs = detect_duplicate_tests(test_cases, threshold=duplicate_threshold)
        AnalysisModel.sync_duplicates(conn, project_id, dup_pairs)

        report = AnalysisEngine.build_project_summary(conn, project_id)

        if save_snapshot:
            label = snapshot_label.strip() or f"{project['version']} Analysis"
            snapshot_id = AnalysisModel.save_snapshot(
                conn,
                project_id=project_id,
                snapshot_label=label,
                project_version=project["version"],
                metrics={
                    **report["metrics"],
                    **report["execution"],
                    "duplicate_count": report["open_duplicate_count"],
                    "snapshot_details": {
                        "by_category": report["metrics"]["by_category"],
                        "req_statuses": {
                            r["req_code"]: r["coverage_status"]
                            for r in report["analyzed_requirements"]
                        },
                    },
                },
            )
            report["snapshot_id"] = snapshot_id

        ProjectModel.touch(conn, project_id)
        return report

    @staticmethod
    def build_project_summary(
        conn: sqlite3.Connection,
        project_id: int,
    ) -> dict[str, Any]:
        """Compute real-time coverage, gaps, duplicates, and execution state without mutating data."""
        project = ProjectModel.get_by_id(conn, project_id)
        requirements = RequirementModel.list_by_project(conn, project_id)
        test_cases = TestCaseModel.list_by_project(conn, project_id)
        mappings = MappingModel.list_by_project(conn, project_id)
        duplicates = AnalysisModel.list_duplicates(conn, project_id)

        coverage_data = analyze_coverage(requirements, test_cases, mappings)
        analyzed_reqs = coverage_data["requirements"]
        metrics = calculate_coverage_metrics(analyzed_reqs)
        gaps = detect_coverage_gaps(analyzed_reqs)
        execution = track_execution_progress(test_cases)

        open_duplicates = [d for d in duplicates if d["status"] == "open"]
        pending_suggestions = [m for m in mappings if m["mapping_type"] == "suggested"]
        impacted_mappings = [m for m in mappings if m["mapping_type"] == "needs_review"]

        return {
            "project": project,
            "requirements": requirements,
            "test_cases": test_cases,
            "mappings": mappings,
            "analyzed_requirements": analyzed_reqs,
            "orphan_test_cases": coverage_data["orphan_test_cases"],
            "status_counts": coverage_data["status_counts"],
            "metrics": metrics,
            "gaps": gaps,
            "execution": execution,
            "duplicates": duplicates,
            "open_duplicate_count": len(open_duplicates),
            "pending_suggestions": pending_suggestions,
            "impacted_mappings": impacted_mappings,
        }

    @staticmethod
    def compare_snapshots(
        snapshot_a: dict[str, Any],
        snapshot_b: dict[str, Any],
    ) -> dict[str, Any]:
        """Compare two project snapshots (A = baseline, B = target) and return deltas."""
        req_map_a = snapshot_a.get("details", {}).get("req_statuses", {})
        req_map_b = snapshot_b.get("details", {}).get("req_statuses", {})
        all_codes = sorted(set(req_map_a.keys()) | set(req_map_b.keys()))

        newly_covered = []
        regressed = []
        newly_added = []
        unchanged = []

        for code in all_codes:
            st_a = req_map_a.get(code)
            st_b = req_map_b.get(code)
            if st_a is None:
                newly_added.append({"req_code": code, "status_b": st_b})
            elif st_a != "covered" and st_b == "covered":
                newly_covered.append({"req_code": code, "from": st_a, "to": st_b})
            elif st_a == "covered" and st_b != "covered":
                regressed.append({"req_code": code, "from": st_a, "to": st_b})
            else:
                unchanged.append({"req_code": code, "status": st_b})

        return {
            "baseline": snapshot_a,
            "target": snapshot_b,
            "coverage_delta": round(
                float(snapshot_b["coverage_percentage"]) - float(snapshot_a["coverage_percentage"]), 1
            ),
            "requirements_delta": int(snapshot_b["total_requirements"]) - int(snapshot_a["total_requirements"]),
            "test_cases_delta": int(snapshot_b["total_test_cases"]) - int(snapshot_a["total_test_cases"]),
            "uncovered_delta": int(snapshot_b["uncovered_requirements"]) - int(snapshot_a["uncovered_requirements"]),
            "duplicate_delta": int(snapshot_b["duplicate_count"]) - int(snapshot_a["duplicate_count"]),
            "pass_rate_delta": round(
                float(snapshot_b["execution_pass_rate"]) - float(snapshot_a["execution_pass_rate"]), 1
            ),
            "newly_covered": newly_covered,
            "regressed": regressed,
            "newly_added": newly_added,
            "unchanged_count": len(unchanged),
        }

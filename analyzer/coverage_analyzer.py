"""Evaluates per-requirement coverage status and traceability relationships."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def analyze_coverage(
    requirements: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    mappings: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute per-requirement coverage statuses, linked tests, and orphan test cases."""
    tc_by_id = {int(tc["id"]): tc for tc in test_cases if not tc.get("is_archived", 0)}
    req_mappings: dict[int, list[dict[str, Any]]] = defaultdict(list)
    tc_mappings: dict[int, list[dict[str, Any]]] = defaultdict(list)

    for m in mappings:
        tc_id = int(m["test_case_id"])
        if tc_id not in tc_by_id:
            continue
        req_id = int(m["requirement_id"])
        req_mappings[req_id].append(m)
        tc_mappings[tc_id].append(m)

    requirement_results: list[dict[str, Any]] = []
    status_counts = {
        "covered": 0,
        "needs_review": 0,
        "suggested": 0,
        "uncovered": 0,
    }

    for req in requirements:
        req_id = int(req["id"])
        attached = req_mappings.get(req_id, [])

        confirmed = [m for m in attached if m["mapping_type"] == "confirmed"]
        needs_review = [m for m in attached if m["mapping_type"] == "needs_review"]
        suggested = [m for m in attached if m["mapping_type"] == "suggested"]
        rejected = [m for m in attached if m["mapping_type"] == "rejected"]

        if confirmed and not req.get("impact_flag", 0) and not needs_review:
            cov_status = "covered"
        elif needs_review or (req.get("impact_flag", 0) and (confirmed or needs_review)):
            cov_status = "needs_review"
        elif confirmed:
            cov_status = "covered"
        elif suggested:
            cov_status = "suggested"
        else:
            cov_status = "uncovered"

        status_counts[cov_status] += 1

        # Verification health of confirmed tests (Passed/Failed/Blocked/Not Run)
        confirmed_tcs = [tc_by_id[int(m["test_case_id"])] for m in confirmed if int(m["test_case_id"]) in tc_by_id]
        exec_statuses = [tc["execution_status"] for tc in confirmed_tcs]
        if not confirmed_tcs:
            verification_state = "Unverified"
        elif all(s == "Passed" for s in exec_statuses):
            verification_state = "Verified Passed"
        elif any(s == "Failed" for s in exec_statuses):
            verification_state = "Execution Failed"
        elif any(s == "Blocked" for s in exec_statuses):
            verification_state = "Execution Blocked"
        else:
            verification_state = "Execution Pending"

        requirement_results.append(
            {
                **req,
                "coverage_status": cov_status,
                "verification_state": verification_state,
                "confirmed_mappings": confirmed,
                "needs_review_mappings": needs_review,
                "suggested_mappings": suggested,
                "rejected_mappings": rejected,
                "confirmed_count": len(confirmed),
                "suggested_count": len(suggested),
                "needs_review_count": len(needs_review),
                "active_mappings": confirmed + needs_review + suggested,
            }
        )

    orphan_test_cases = [
        tc
        for tc_id, tc in tc_by_id.items()
        if not any(
            m["mapping_type"] in ("confirmed", "needs_review", "suggested")
            for m in tc_mappings.get(tc_id, [])
        )
    ]

    return {
        "requirements": requirement_results,
        "status_counts": status_counts,
        "orphan_test_cases": orphan_test_cases,
        "req_mappings": dict(req_mappings),
        "tc_mappings": dict(tc_mappings),
    }

"""Detects duplicate or highly overlapping test cases within a project."""

from __future__ import annotations

from typing import Any

from utils.text_processor import build_idf, combined_text_similarity, tokenize


def detect_duplicate_tests(
    test_cases: list[dict[str, Any]],
    threshold: float = 0.60,
) -> list[dict[str, Any]]:
    """Compare pairs of active test cases and flag exact or near-duplicate overlap."""
    active_tests = [tc for tc in test_cases if not tc.get("is_archived", 0)]
    if len(active_tests) < 2:
        return []

    token_map: dict[int, list[str]] = {}
    raw_map: dict[int, str] = {}
    corpus: list[list[str]] = []

    for tc in active_tests:
        tc_id = int(tc["id"])
        raw = (
            f"{tc.get('title', '')} {tc.get('description', '')} "
            f"{tc.get('steps', '')} {tc.get('expected_result', '')}"
        )
        tokens = tokenize(raw)
        token_map[tc_id] = tokens
        raw_map[tc_id] = raw
        corpus.append(tokens)

    idf = build_idf(corpus)
    duplicates: list[dict[str, Any]] = []

    for i in range(len(active_tests)):
        tc_a = active_tests[i]
        id_a = int(tc_a["id"])
        for j in range(i + 1, len(active_tests)):
            tc_b = active_tests[j]
            id_b = int(tc_b["id"])

            score, shared = combined_text_similarity(
                token_map[id_a],
                token_map[id_b],
                raw_map[id_a],
                raw_map[id_b],
                idf=idf,
            )
            if score < threshold:
                continue

            if score >= 0.90:
                level = "Exact Duplicate"
            elif score >= 0.78:
                level = "High Overlap"
            else:
                level = "Similar Variant"

            duplicates.append(
                {
                    "test_case_a_id": min(id_a, id_b),
                    "test_case_b_id": max(id_a, id_b),
                    "tc_a_code": tc_a["tc_code"],
                    "tc_b_code": tc_b["tc_code"],
                    "similarity_score": round(score, 4),
                    "duplicate_level": level,
                    "shared_terms": ", ".join(shared[:10]),
                }
            )

    duplicates.sort(key=lambda item: item["similarity_score"], reverse=True)
    return duplicates

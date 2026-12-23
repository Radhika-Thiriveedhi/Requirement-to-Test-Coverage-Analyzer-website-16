"""Smart offline matcher suggesting requirement-to-test-case relationships."""

from __future__ import annotations

from typing import Any

from utils.text_processor import (
    build_idf,
    combined_text_similarity,
    extract_explicit_req_codes,
    tfidf_cosine,
    tokenize,
)


def _idf_weighted_recall(
    req_tokens: list[str],
    tc_tokens: list[str],
    idf: dict[str, float],
) -> float:
    """Measure how much of the requirement's high-signal vocabulary appears in the test case."""
    req_set = set(req_tokens)
    tc_set = set(tc_tokens)
    if not req_set or not tc_set:
        return 0.0
    total_weight = sum(idf.get(t, 1.0) for t in req_set)
    matched_weight = sum(idf.get(t, 1.0) for t in (req_set & tc_set))
    return matched_weight / max(total_weight, 1e-9)


def match_requirements_to_tests(
    requirements: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    threshold: float = 0.28,
    max_suggestions_per_req: int = 5,
) -> list[dict[str, Any]]:
    """Suggest candidate many-to-many requirement-to-test mappings (never auto-confirms)."""
    if not requirements or not test_cases:
        return []

    req_token_map: dict[int, list[str]] = {}
    req_raw_map: dict[int, str] = {}
    tc_token_map: dict[int, list[str]] = {}
    tc_raw_map: dict[int, str] = {}
    tc_explicit_map: dict[int, set[str]] = {}

    corpus: list[list[str]] = []
    for req in requirements:
        raw = f"{req.get('title', '')} {req.get('description', '')}"
        # Title tokens included twice to emphasize core intent over incidental wording
        tokens = tokenize(req.get("title", "")) + tokenize(req.get("description", ""))
        req_token_map[int(req["id"])] = tokens
        req_raw_map[int(req["id"])] = raw
        corpus.append(tokens)

    for tc in test_cases:
        raw = (
            f"{tc.get('title', '')} {tc.get('description', '')} "
            f"{tc.get('steps', '')} {tc.get('expected_result', '')}"
        )
        tokens = (
            tokenize(tc.get("title", "")) * 2
            + tokenize(tc.get("description", ""))
            + tokenize(tc.get("steps", ""))
            + tokenize(tc.get("expected_result", ""))
        )
        tc_id = int(tc["id"])
        tc_token_map[tc_id] = tokens
        tc_raw_map[tc_id] = raw
        tc_explicit_map[tc_id] = extract_explicit_req_codes(raw)
        corpus.append(tokens)

    idf = build_idf(corpus)
    generic_actors = {"user", "customer", "admin", "member", "account", "item", "data", "page"}
    suggestions: list[dict[str, Any]] = []

    for req in requirements:
        req_id = int(req["id"])
        req_code = str(req.get("req_code", "")).upper()
        req_tokens = req_token_map[req_id]
        req_candidates: list[dict[str, Any]] = []

        for tc in test_cases:
            tc_id = int(tc["id"])
            tc_tokens = tc_token_map[tc_id]

            base_score, shared_terms = combined_text_similarity(
                req_tokens,
                tc_tokens,
                req_raw_map[req_id],
                tc_raw_map[tc_id],
                idf=idf,
            )
            cos_score = tfidf_cosine(req_tokens, tc_tokens, idf=idf)
            weighted_recall = _idf_weighted_recall(req_tokens, tc_tokens, idf)

            # Blend IDF-weighted semantic recall with cosine and sequence cues
            score = (0.48 * cos_score) + (0.37 * weighted_recall) + (0.15 * base_score)

            # Require at least one non-generic domain concept unless >= 2 shared terms exist
            distinctive_shared = [
                t for t in shared_terms if t not in generic_actors
            ]
            explicit_match = req_code in tc_explicit_map[tc_id]

            if explicit_match:
                score = max(score, 0.92)
                reason = f"Explicit {req_code} reference detected"
                if shared_terms:
                    reason += f"; shared concepts: {', '.join(shared_terms[:5])}"
            else:
                if not distinctive_shared and len(shared_terms) < 2:
                    continue
                # Small category/module affinity bonus when semantic terms already match
                if (
                    req.get("category", "").lower() in tc.get("module", "").lower()
                    or tc.get("module", "").lower() in req.get("category", "").lower()
                ) and distinctive_shared:
                    score = min(score + 0.05, 0.99)
                reason = f"Matched concepts: {', '.join(shared_terms[:6])}"

            score = round(min(max(score, 0.0), 1.0), 4)
            if score >= threshold:
                req_candidates.append(
                    {
                        "requirement_id": req_id,
                        "test_case_id": tc_id,
                        "similarity_score": score,
                        "match_reason": reason,
                        "matched_terms": ", ".join(shared_terms[:8]),
                        "mapping_type": "suggested",
                        "source": "auto",
                    }
                )

        req_candidates.sort(key=lambda item: item["similarity_score"], reverse=True)
        suggestions.extend(req_candidates[:max_suggestions_per_req])

    return suggestions

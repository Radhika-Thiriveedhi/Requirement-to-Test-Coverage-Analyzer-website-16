"""Offline NLP text normalization, stemming, synonym folding, and similarity engine."""

from __future__ import annotations

import math
import re
from collections import Counter
from difflib import SequenceMatcher

# Common English & QA boilerplate stop words removed before similarity scoring
STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "where",
    "to", "of", "in", "on", "at", "by", "for", "with", "from", "as", "into",
    "is", "are", "was", "were", "be", "been", "being", "am",
    "should", "shall", "must", "will", "would", "can", "could", "may", "might",
    "able", "verify", "verifies", "verified", "check", "checks", "checked",
    "ensure", "ensures", "test", "tests", "testing", "case", "requirement",
    "system", "application", "app", "page", "screen", "feature", "functionality",
    "that", "this", "these", "those", "it", "its", "their", "they", "them",
    "via", "using", "use", "used", "correctly", "properly", "successfully",
    "valid", "given", "expected", "result", "step", "steps", "after", "before",
}

# Domain synonym canonical map so related QA phrasing links cleanly offline
SYNONYM_MAP = {
    "register": "register",
    "registration": "register",
    "signup": "register",
    "onboard": "register",
    "onboarding": "register",
    "enroll": "register",
    "login": "login",
    "signin": "login",
    "authenticate": "login",
    "authentication": "login",
    "auth": "login",
    "credential": "credential",
    "credentials": "credential",
    "logout": "logout",
    "signout": "logout",
    "disconnect": "logout",
    "password": "password",
    "passcode": "password",
    "passphrase": "password",
    "pwd": "password",
    "reset": "reset",
    "recover": "reset",
    "recovery": "reset",
    "forgot": "reset",
    "profile": "profile",
    "account": "profile",
    "settings": "setting",
    "setting": "setting",
    "preference": "setting",
    "preferences": "setting",
    "update": "update",
    "modify": "update",
    "edit": "update",
    "change": "update",
    "save": "update",
    "delete": "delete",
    "remove": "delete",
    "erase": "delete",
    "cancel": "cancel",
    "terminate": "cancel",
    "search": "search",
    "find": "search",
    "filter": "filter",
    "query": "search",
    "lookup": "search",
    "export": "export",
    "download": "export",
    "report": "report",
    "upload": "upload",
    "import": "upload",
    "attach": "upload",
    "pay": "payment",
    "payment": "payment",
    "payments": "payment",
    "billing": "payment",
    "invoice": "invoice",
    "checkout": "checkout",
    "purchase": "checkout",
    "order": "order",
    "cart": "cart",
    "basket": "cart",
    "notify": "notification",
    "notification": "notification",
    "notifications": "notification",
    "alert": "notification",
    "email": "email",
    "mail": "email",
    "permission": "permission",
    "permissions": "permission",
    "role": "role",
    "roles": "role",
    "access": "access",
    "authorize": "access",
    "authorization": "access",
    "lock": "lock",
    "lockout": "lock",
    "throttle": "limit",
    "limit": "limit",
    "rate": "limit",
    "validate": "validate",
    "validation": "validate",
    "error": "error",
    "invalid": "invalid",
    "expire": "expire",
    "expiration": "expire",
    "timeout": "expire",
    "session": "session",
    "token": "token",
    "otp": "otp",
    "mfa": "mfa",
    "2fa": "mfa",
}

EXACT_STEM_OVERRIDES = {
    "logging": "login",
    "logged": "login",
    "registers": "register",
    "registered": "register",
    "registering": "register",
    "updates": "update",
    "updated": "update",
    "updating": "update",
    "resets": "reset",
    "resetting": "reset",
    "profiles": "profile",
    "passwords": "password",
    "orders": "order",
    "ordered": "order",
    "ordering": "order",
    "creating": "create",
    "created": "create",
    "creates": "create",
    "creation": "create",
    "deleting": "delete",
    "deleted": "delete",
    "deletion": "delete",
    "searching": "search",
    "searched": "search",
    "filtering": "filter",
    "filtered": "filter",
    "uploading": "upload",
    "uploaded": "upload",
    "exporting": "export",
    "exported": "export",
    "paying": "payment",
    "paid": "payment",
    "verifying": "verify",
    "validating": "validate",
    "validated": "validate",
    "sessions": "session",
    "tokens": "token",
    "users": "user",
    "user": "user",
    "customers": "user",
    "customer": "user",
    "member": "user",
    "members": "user",
}


def light_stem(word: str) -> str:
    """Apply lightweight deterministic English + QA stemming."""
    w = word.lower().strip()
    if w in EXACT_STEM_OVERRIDES:
        return EXACT_STEM_OVERRIDES[w]
    if w in SYNONYM_MAP:
        return SYNONYM_MAP[w]

    # Common derivational suffixes
    for suffix, replacement in (
        ("ational", "ate"),
        ("ization", "ize"),
        ("isation", "ize"),
        ("ations", "ate"),
        ("ation", ""),
        ("ition", ""),
        ("ments", ""),
        ("ment", ""),
        ("iness", "y"),
        ("ness", ""),
        ("ities", "y"),
        ("ity", ""),
        ("ings", ""),
        ("ing", ""),
        ("ied", "y"),
        ("ies", "y"),
        ("ed", ""),
        ("es", ""),
        ("s", ""),
    ):
        if len(w) > len(suffix) + 2 and w.endswith(suffix):
            stemmed = w[: -len(suffix)] + replacement
            return SYNONYM_MAP.get(stemmed, EXACT_STEM_OVERRIDES.get(stemmed, stemmed))
    return SYNONYM_MAP.get(w, w)


def tokenize(text: str, keep_stop_words: bool = False) -> list[str]:
    """Tokenize and normalize text into canonical stemmed domain tokens."""
    if not text:
        return []
    # Expand common two-word phrases before tokenizing
    normalized = text.lower()
    normalized = normalized.replace("log in", "login").replace("sign in", "login")
    normalized = normalized.replace("log out", "logout").replace("sign out", "logout")
    normalized = normalized.replace("sign up", "register")
    normalized = normalized.replace("two factor", "mfa").replace("two-factor", "mfa")

    raw_words = re.findall(r"[a-z0-9]+", normalized)
    tokens: list[str] = []
    for word in raw_words:
        if len(word) < 2 and not word.isdigit():
            continue
        if not keep_stop_words and word in STOP_WORDS:
            continue
        stem = light_stem(word)
        if not keep_stop_words and stem in STOP_WORDS:
            continue
        if len(stem) >= 2 or stem.isdigit():
            tokens.append(stem)
    return tokens


def clean_whitespace(text: str) -> str:
    """Collapse excessive whitespace into clean single spaces."""
    return re.sub(r"\s+", " ", (text or "")).strip()


def extract_explicit_req_codes(text: str) -> set[str]:
    """Find explicit requirement identifiers like REQ-01, FR_12, REQ104 in text."""
    if not text:
        return set()
    matches = re.findall(r"\b(?:REQ|FR|NFR|BR|SR)[-_ ]?\d{1,5}\b", text, flags=re.IGNORECASE)
    normalized = set()
    for m in matches:
        normalized.add(re.sub(r"[-_ ]+", "-", m.upper()))
    return normalized


def build_idf(corpus_tokens: list[list[str]]) -> dict[str, float]:
    """Compute smoothed inverse document frequency across a token corpus."""
    doc_count = max(len(corpus_tokens), 1)
    df: Counter[str] = Counter()
    for tokens in corpus_tokens:
        df.update(set(tokens))
    return {
        term: math.log((doc_count + 1) / (freq + 1)) + 1.0
        for term, freq in df.items()
    }


def tfidf_cosine(
    tokens_a: list[str],
    tokens_b: list[str],
    idf: dict[str, float] | None = None,
) -> float:
    """Calculate TF-IDF weighted cosine similarity between two token lists."""
    if not tokens_a or not tokens_b:
        return 0.0
    tf_a = Counter(tokens_a)
    tf_b = Counter(tokens_b)
    all_terms = set(tf_a.keys()) | set(tf_b.keys())

    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for term in all_terms:
        weight = idf.get(term, 1.0) if idf else 1.0
        wa = (tf_a[term] / len(tokens_a)) * weight if tf_a[term] else 0.0
        wb = (tf_b[term] / len(tokens_b)) * weight if tf_b[term] else 0.0
        dot += wa * wb
        norm_a += wa * wa
        norm_b += wb * wb

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))


def jaccard_similarity(tokens_a: list[str], tokens_b: list[str]) -> float:
    """Compute set-based Jaccard overlap between two token sequences."""
    set_a = set(tokens_a)
    set_b = set(tokens_b)
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def sequence_similarity(text_a: str, text_b: str) -> float:
    """Compute normalized character/token order similarity."""
    a = clean_whitespace(text_a).lower()
    b = clean_whitespace(text_b).lower()
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def combined_text_similarity(
    tokens_a: list[str],
    tokens_b: list[str],
    raw_a: str,
    raw_b: str,
    idf: dict[str, float] | None = None,
) -> tuple[float, list[str]]:
    """Compute blended similarity score (0..1) and shared semantic terms."""
    cos = tfidf_cosine(tokens_a, tokens_b, idf)
    jac = jaccard_similarity(tokens_a, tokens_b)
    seq = sequence_similarity(" ".join(tokens_a), " ".join(tokens_b))

    shared = sorted(set(tokens_a) & set(tokens_b))
    # Recall boost for short requirement texts whose key concepts appear in a longer test
    if tokens_a and tokens_b:
        smaller = min(len(set(tokens_a)), len(set(tokens_b)))
        coverage_overlap = len(shared) / max(smaller, 1)
    else:
        coverage_overlap = 0.0

    # Blend weighted components; cap at 0.99 unless texts are literally identical
    score = (0.42 * cos) + (0.24 * jac) + (0.22 * coverage_overlap) + (0.12 * seq)
    if clean_whitespace(raw_a).lower() == clean_whitespace(raw_b).lower() and raw_a.strip():
        score = 1.0
    return round(min(max(score, 0.0), 1.0), 4), shared

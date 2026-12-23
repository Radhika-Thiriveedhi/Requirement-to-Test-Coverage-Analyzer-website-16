# Offline Matching & Duplicate Detection Engine

TestMap combines TF-IDF cosine similarity, IDF concept recall, and domain synonym folding (`threshold=0.28` suggested, `>= 0.62` high confidence) while preventing auto-confirmed coverage inflation.

## Duplicate Heuristics

Pairs exceeding `DUPLICATE_THRESHOLD` (`0.60`) surface in `/duplicate-tests` as `Exact Duplicate` or `High Overlap`.

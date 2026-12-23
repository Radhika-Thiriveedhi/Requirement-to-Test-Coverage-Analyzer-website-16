# TestMap Traceability & Matching Pipeline

TestMap extracts requirements and test scripts from multi-format documents, computes TF-IDF + QA-synonym similarity candidates for human confirmation, tracks change impacts across requirement edits, and detects redundant test scenarios.

## Coverage Lifecycle

- `covered`: one or more human-confirmed test mappings
- `needs_review`: confirmed mapping flagged after requirement revision
- `suggested`: automated candidate awaiting QA confirmation
- `uncovered`: zero linked or suggested mappings

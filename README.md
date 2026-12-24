# TestMap — Requirement-to-Test Coverage Analyzer

**TestMap** is a local Python, Flask, and SQLite QA workbench that links software requirements with test cases, surfaces candidate mappings for human confirmation, flags modified requirements for impact review, detects duplicate test scripts, prioritizes uncovered critical gaps, tracks test execution progress, and exports PDF/Excel/CSV reports.

## Key Capabilities

- **Multi-Format Document Ingestion**: Read requirements and test suites from `.pdf` (`pypdf`), `.docx` (`python-docx` paragraphs & tables), `.csv`, `.xlsx` / `.xls` (`pandas` + `openpyxl`), and `.txt` / `.md`.
- **Smart Candidate Matching (Human-Confirmed)**: Uses offline TF-IDF cosine similarity, IDF-weighted concept recall, stemming, and QA synonym folding to propose likely requirement-to-test pairs without auto-claiming coverage.
- **Interactive Many-to-Many Traceability Matrix**: One requirement can be covered by multiple test cases, and one test case can cover multiple requirements. Confirm, reject, or manually link pairs directly in the matrix grid.
- **Requirement Change Impact Review**: Editing a requirement's specification automatically bumps its version and moves confirmed test mappings to `Needs Review` until QA re-verifies them.
- **Duplicate Test Detection**: Flags exact duplicates, high-overlap scenarios, and similar variants side-by-side so QA teams can consolidate or dismiss intentional variants.
- **Prioritized Coverage Gaps**: Ranks uncovered requirements by business priority and security/payment sensitivity, with one-click test creation pre-linked to the gap.
- **Execution Progress & Version Comparison**: Track `Passed`, `Failed`, `Blocked`, and `Not Run` statuses inline, capture named baseline snapshots, and compare coverage deltas across project versions.
- **Zero-Key Offline Reports**: Generate formatted PDF reports (`ReportLab`), 6-sheet Excel workbooks (`openpyxl`), and CSV matrices locally.

## Project Structure

```text
TestMap/
├── app.py                     # Flask application factory & entrypoint
├── config.py                  # Configuration, thresholds & security settings
├── requirements.txt           # Pinned Python dependencies
├── database/db.py             # SQLite schema & connection lifecycle
├── analyzer/                  # Offline NLP matching, coverage, duplicates, gaps & engine
├── models/                    # SQLite repository layer
├── services/                  # Business logic & PDF/Excel/CSV report generation
├── routes/                    # Modular Flask blueprints
├── utils/                     # Text processing, validators, file handling & CSRF helpers
├── templates/                 # Responsive Jinja2 views (Bootstrap 5 + Chart.js)
├── static/                    # Warm linen/terracotta/sage CSS, JS & logo
├── sample_data/               # Sample requirements & test case datasets
├── tests/                     # Pytest suite covering readers, engine & HTTP routes
└── instance/testmap.db        # Local SQLite database (auto-initialized)
```

## Quick Start

```bash
cd TestMap
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5056` in your browser. Two showcase projects (`AUTH-01` 80% baseline example and `SHOP-02` full multi-module showcase) are seeded automatically on first launch when the database is empty.

## Running Tests

```bash
cd TestMap
pytest
```

## JSON REST API

- `GET /api/health` & `GET /api/diagnostics`
- `GET /api/projects`, `GET /api/projects/<id>/summary`, `GET /api/projects/<id>/gaps`
- Full docs: [docs/API_REFERENCE.md](docs/API_REFERENCE.md)

## Documentation Index

- [Architecture](docs/ARCHITECTURE.md) · [Security](docs/SECURITY.md) · [Matching Engine](docs/MATCHING_ENGINE.md) · [Testing Guide](docs/TESTING_GUIDE.md)

## Quality & Continuous Integration

Every commit runs automated pytest verification, static hygiene/duplication scanning (`scripts/check_quality.py`), and offline Flask smoke checks (`scripts/verify_platform.py`).

## Analytics & Governance APIs

- Priority-Weighted Coverage (`GET /api/analytics/coverage`) — [docs/COVERAGE_ANALYTICS.md](docs/COVERAGE_ANALYTICS.md)
- Suite Execution Readiness (`GET /api/analytics/suite-efficiency`) — [docs/SUITE_EFFICIENCY.md](docs/SUITE_EFFICIENCY.md)
- [Contributors Roster](docs/CONTRIBUTORS.md) & [Contribution Guide](docs/CONTRIBUTING_GUIDE.md)

## Release Baseline

Version `1.0.0` — Offline-verified Requirement-to-Test Coverage & Traceability Workbench.

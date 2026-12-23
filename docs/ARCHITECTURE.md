# TestMap Architecture

Modular Flask blueprints (`main`, `projects`, `requirements`, `test_cases`, `upload`, `coverage`, `reports`, `api`) connect SQLite repositories cleanly with an offline TF-IDF requirement-to-test matcher.

## Database Schema

- `projects`: workspace metadata and release versions
- `requirements`: normalized specs, version counters, and change-impact flags
- `test_cases`: test steps, module tags, and execution statuses
- `mappings`: many-to-many requirement/test links (`confirmed`, `suggested`, `needs_review`, `rejected`)

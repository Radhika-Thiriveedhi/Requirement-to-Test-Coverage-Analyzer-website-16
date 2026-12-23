# Engineering Contribution Guide

- Keep route validation and template macros DRY across blueprints and Jinja views.
- Write all DOM updates using safe `createElement` and `textContent` APIs.
- Cover every change with isolated pytest cases.

## Pre-PR Checklist

Run `python -m pytest -q && python scripts/check_quality.py` cleanly before opening PRs.

See [Weighted Coverage Analytics](COVERAGE_ANALYTICS.md) for priority weighting rules.

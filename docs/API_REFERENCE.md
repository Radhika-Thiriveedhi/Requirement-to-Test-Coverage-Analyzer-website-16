# TestMap API Reference

- `GET /api/health` — SQLite table readiness and config posture.
- `GET /api/diagnostics` — Matching and duplicate threshold inventory.
- `GET /api/projects` — Registered workspace projects.

## Project Sub-Resources

- `GET /api/projects/<id>/summary` — Real-time coverage & execution metrics.
- `GET /api/projects/<id>/requirements` — Filterable requirement list.
- `GET /api/projects/<id>/test-cases` — Filterable test case suite.
- `GET /api/projects/<id>/gaps` — Prioritized uncovered gaps.

## Coverage Matrix Analytics Endpoints

- `GET /api/analytics/coverage` — Cross-project weighted coverage posture.
- `GET /api/projects/<id>/coverage-analytics` — Project gap density & category breakdown.

## Suite Efficiency Endpoints

- `GET /api/analytics/suite-efficiency` — Workspace execution readiness & release gate summary.
- `GET /api/projects/<id>/efficiency-audit` — Per-project bloat & module failure ranking.

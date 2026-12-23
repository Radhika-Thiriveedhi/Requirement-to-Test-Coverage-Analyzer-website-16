# Weighted Requirement Coverage & Risk Analytics

`analyzer/matrix_analytics.py` weights `Critical` (4x), `High` (3x), `Medium` (2x), and `Low` (1x) requirements so uncovered security/business functionality is prioritized properly.

## Exposure Bands

- `Critical`: `>= 50%` uncovered or impacted
- `Elevated`: `>= 20%` uncovered or impacted
- Endpoints: `GET /api/analytics/coverage` and `GET /api/projects/<id>/coverage-analytics`.

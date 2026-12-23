# Operations Runbook

## Health Verification

Poll `GET /api/health` cleanly to confirm `table_count >= 4` and active session security settings.

## Maintenance

Generated Excel, PDF, and CSV files under `generated_reports/` can be safely regenerated at any time from persisted project records.

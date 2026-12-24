# TestMap v1.0.0 Release Notes

- Eliminated Python/HTML duplication across forms, PDF tables, and empty-state templates (`0` code/HTML dupes).
- Replaced `.innerHTML` DOM sinks in `static/js/coverage_matrix.js` and added `Cross-Origin-Opener-Policy` + strict redirect/CSRF guards.

## Analytics & Verification

- Added `matrix_analytics.py` and `suite_efficiency.py` with REST JSON APIs.
- Automated pytest suite, static quality checks, and offline smoke runs via GitHub Actions CI.

## Release Status: Verified

All tests, static quality checks, and smoke verifications pass.

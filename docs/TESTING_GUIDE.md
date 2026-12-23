# Testing & QA Guide

Tests isolate SQLite databases per case via `app_factory` in `tests/conftest.py`.

```bash
python -m pytest -v
```

## Offline QA Commands

```bash
python scripts/check_quality.py
python scripts/verify_platform.py
```

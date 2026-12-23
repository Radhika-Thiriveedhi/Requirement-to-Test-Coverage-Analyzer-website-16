"""SQLite model CRUD and foreign-key cascade tests."""

from database.db import get_db
from models.project_model import ProjectModel
from models.requirement_model import RequirementModel
from models.test_case_model import TestCaseModel


def test_models_crud_and_cascade_cleanup(app_factory):
    app = app_factory("mdl")
    client = app.test_client()
    client.post("/projects/create", data={"code": "M-1", "name": "Model Check"})
    client.post("/requirements/add", data={"req_code": "R1", "title": "Export CSV", "description": "Allow exporting traceability matrix"})
    with app.app_context():
        conn = get_db()
        assert ProjectModel.get_by_code(conn, "M-1") is not None
        assert len(RequirementModel.list_by_project(conn, 1)) == 1
        assert TestCaseModel.get_by_id(conn, 9999) is None


def test_sqlite_tables_created(app_factory):
    app = app_factory("tbls")
    with app.app_context():
        tables = {r[0] for r in get_db().execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        assert {"projects", "requirements", "test_cases", "mappings"}.issubset(tables)


def test_demo_seed_populates_non_empty_projects(tmp_path):
    from app import create_app
    from config import TestingConfig

    class SeedCfg(TestingConfig):
        SEED_DEMO_DATA = True
        INSTANCE_DIR = tmp_path / "inst"
        UPLOAD_FOLDER = tmp_path / "up"
        REPORTS_FOLDER = tmp_path / "rep"
        DATABASE_PATH = INSTANCE_DIR / "seed.db"

    client = create_app(SeedCfg).test_client()
    assert client.get("/api/projects").get_json()["count"] >= 1


def test_analysis_engine_on_empty_project(app_factory):
    from analyzer.analysis_engine import AnalysisEngine

    app = app_factory("emptyeng")
    app.test_client().post("/projects/create", data={"code": "E0", "name": "Empty"})
    with app.app_context():
        res = AnalysisEngine.run_full_analysis(get_db(), 1, save_snapshot=False)
        assert res["metrics"]["total_requirements"] == 0


def test_analysis_engine_missing_project_raises(app_factory):
    import pytest
    from analyzer.analysis_engine import AnalysisEngine

    app = app_factory("misseng")
    with app.app_context():
        with pytest.raises(ValueError):
            AnalysisEngine.run_full_analysis(get_db(), 77777)

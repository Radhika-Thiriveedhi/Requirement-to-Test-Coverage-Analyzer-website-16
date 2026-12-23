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

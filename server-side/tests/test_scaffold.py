"""担当C: 起動・未準備状態・公開ルートを確認する。業務機能のテストではない。"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


def test_health_reports_scaffold_without_model_or_database():
    with TestClient(app) as client:
        response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "scaffold",
        "model_loaded": False,
        "database_ready": False,
        "model_version": None,
    }


def test_documentation_and_openapi_are_available():
    with TestClient(app) as client:
        assert client.get("/docs").status_code == 200
        assert client.get("/redoc").status_code == 200
        response = client.get("/openapi.json")
    assert response.status_code == 200
    assert set(response.json()["paths"]) == {"/api/v1/health"}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/v1/meals/analyze"),
        ("POST", "/api/v1/recommendations"),
        ("GET", "/api/v1/recipes/recipe_001"),
    ],
)
def test_unimplemented_features_are_not_exposed(method, path):
    with TestClient(app) as client:
        assert client.request(method, path).status_code == 404

from fastapi.testclient import TestClient

from app.schemas.errors import ApiError, ERROR_STATUS
from app.schemas.recommendations import RecommendationRequest


def test_validation_failure_uses_common_envelope(app):
    @app.post("/test-validation")
    def validate(payload: RecommendationRequest):
        return payload
    with TestClient(app) as client:
        response = client.post("/test-validation", json={"budget_yen": -1})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "VALIDATION_ERROR", "message": "入力内容を確認してください。"}}


def test_all_domain_error_codes_keep_their_status(app):
    @app.get("/test-error/{code}")
    def error(code: str):
        raise ApiError(code, "テスト用エラー")
    with TestClient(app) as client:
        for code, status in ERROR_STATUS.items():
            response = client.get(f"/test-error/{code}")
            assert response.status_code == status
            assert response.json()["error"]["code"] == code


def test_internal_error_does_not_expose_exception(app):
    @app.get("/test-internal-error")
    def error():
        raise RuntimeError("private-path-and-input")
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/test-internal-error")
    assert response.status_code == 500
    assert "private-path-and-input" not in response.text
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"


def test_method_not_allowed_preserves_allow_header(client):
    response = client.post("/api/v1/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"
    assert "GET" in response.headers["allow"]

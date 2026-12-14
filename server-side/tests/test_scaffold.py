"""DB/モデル未準備でも起動し、業務ルートをまだ公開しない。"""
import pytest


def test_health_reports_scaffold_without_model_or_database(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "scaffold", "model_loaded": False,
        "database_ready": False, "model_version": None,
    }


def test_documentation_and_contract_components_are_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    schema = client.get("/openapi.json").json()
    assert set(schema["paths"]) == {"/api/v1/health"}
    assert {"MealAnalysisResponse", "RecommendationRequest", "RecommendationResponse",
            "RecipeDetailResponse", "ErrorResponse", "Nutrition"} <= schema["components"]["schemas"].keys()
    # components内の参照をすべて辿れる（未公開ルートの型も含む）。
    def check(value):
        if isinstance(value, dict):
            if "$ref" in value:
                ref = value["$ref"]
                assert ref.startswith("#/components/schemas/")
                assert ref.rsplit("/", 1)[1] in schema["components"]["schemas"]
            for item in value.values():
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
    check(schema)


@pytest.mark.parametrize(("method", "path"), [
    ("POST", "/api/v1/meals/analyze"), ("POST", "/api/v1/recommendations"),
    ("GET", "/api/v1/recipes/recipe_001"),
])
def test_unimplemented_features_return_common_not_found(client, method, path):
    response = client.request(method, path)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"

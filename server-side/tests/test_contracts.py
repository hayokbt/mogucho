"""契約の境界値と既存Android/MLとの共有項目を検証する。"""
import ast
import json
from pathlib import Path
import re

import pytest
from pydantic import ValidationError

from app.schemas.common import Nutrition
from app.schemas.errors import ErrorResponse
from app.schemas.health import HealthResponse
from app.schemas.meals import MealAnalysisResponse
from app.schemas.recipes import RecipeDetailResponse
from app.schemas.recommendations import RecommendationRequest, RecommendationResponse

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "contracts.json"


@pytest.fixture
def examples():
    return json.loads(EXAMPLES.read_text())


def test_examples_validate_and_round_trip(examples):
    classes = {"health": HealthResponse, "analysis": MealAnalysisResponse,
               "recommendation_request": RecommendationRequest, "recommendation_response": RecommendationResponse,
               "recipe": RecipeDetailResponse, "error": ErrorResponse}
    for name, cls in classes.items():
        value = cls.model_validate(examples[name])
        assert cls.model_validate_json(value.model_dump_json()) == value


@pytest.mark.parametrize("bad", [-1, "12", True, float("nan"), float("inf")])
def test_nutrition_rejects_invalid_values(bad):
    with pytest.raises(ValidationError):
        Nutrition(energy_kcal=bad)


def test_missing_nutrition_is_null_and_known_zero_is_zero():
    result = Nutrition(energy_kcal=0).model_dump(mode="json")
    assert result["energy_kcal"] == 0
    assert result["protein_g"] is None
    assert len(result) == 19


@pytest.mark.parametrize("change", [
    {"budget_yen": None}, {"budget_yen": -1}, {"budget_yen": 1.2}, {"budget_yen": True},
    {"budget_yen": "600"}, {"max_dishes": 0}, {"max_dishes": 4}, {"limit": 4},
    {"budget_yen": 2_147_483_648},
    {"partial_nutrients": ["made_up"]}, {"partial_nutrients": ["energy_kcal", "energy_kcal"]},
    {"user_profile": {"age": 25}},
])
def test_invalid_recommendation_inputs(change):
    with pytest.raises(ValidationError):
        RecommendationRequest.model_validate(change)


def test_partial_and_unknown_nutrition_remain_distinct():
    result = RecommendationRequest(current_nutrition={"energy_kcal": 520},
                                   partial_nutrients=["energy_kcal"])
    assert result.current_nutrition.protein_g is None
    assert result.partial_nutrients == ["energy_kcal"]
    assert "budget_yen" not in result.model_dump()


@pytest.mark.parametrize("change", [
    {"estimated_total_weight_g": 300}, {"dish_name": ""},
    {"price_status": "unavailable"}, {"estimated_price_yen": None},
    {"nutrition_status": "unavailable"}, {"nutrition": {}},
])
def test_analysis_rejects_inconsistent_results(examples, change):
    with pytest.raises(ValidationError):
        MealAnalysisResponse.model_validate({**examples["analysis"], **change})


def test_analysis_rejects_duplicate_ingredients(examples):
    payload = examples["analysis"]
    payload["ingredients"].append(payload["ingredients"][0].copy())
    payload["estimated_total_weight_g"] += payload["ingredients"][0]["estimated_weight_g"]
    with pytest.raises(ValidationError):
        MealAnalysisResponse.model_validate(payload)


def test_analysis_accepts_wholly_unknown_result(examples):
    result = MealAnalysisResponse.model_validate({**examples["analysis"], "nutrition": {},
        "nutrition_status": "unavailable"})
    assert result.nutrition.energy_kcal is None


@pytest.mark.parametrize("kind", ["rank", "duplicates"])
def test_recommendations_validate_rank_and_duplicates(examples, kind):
    payload = examples["recommendation_response"]
    candidate = payload["recommendations"][0]
    if kind == "rank":
        candidate["rank"] = 2
    else:
        candidate["recipes"].append(candidate["recipes"][0].copy())
    with pytest.raises(ValidationError):
        RecommendationResponse.model_validate(payload)


def test_empty_recommendations_are_valid():
    assert RecommendationResponse(recommendations=[]).recommendations == []


@pytest.mark.parametrize("url", ["file:///tmp/recipe", "javascript:alert(1)", "not a url"])
def test_recipe_requires_http_url(examples, url):
    with pytest.raises(ValidationError):
        RecipeDetailResponse.model_validate({**examples["recipe"], "recipe_url": url})


def test_android_nutrients_and_ml_fields_match_contract():
    root = Path(__file__).resolve().parents[2]
    android = (root / "device-side/app/src/main/java/com/example/device_side/a_android/data/local/entity/Entities.kt").read_text()
    fields = set(re.findall(r"val (\w+): Double\?", android.split("data class NutritionValues(")[1].split(") {")[0]))
    assert fields == set(Nutrition.model_fields)
    module = ast.parse((root / "ml/src/food_ml/contracts.py").read_text())
    prediction = next(item for item in module.body if isinstance(item, ast.ClassDef) and item.name == "PredictionResult")
    assert {node.target.id for node in prediction.body if isinstance(node, ast.AnnAssign)} == {"model_version", "dish_name", "dish_confidence", "estimated_total_weight_g", "unidentified_weight_g", "ingredients"}


@pytest.mark.parametrize("values", [
    {"status": "ok", "model_loaded": False, "database_ready": True, "model_version": None},
    {"status": "scaffold", "model_loaded": True, "database_ready": False, "model_version": None},
])
def test_health_does_not_claim_false_readiness(values):
    with pytest.raises(ValidationError):
        HealthResponse.model_validate(values)


def test_price_free_contract_has_exact_keys_and_rejects_legacy_fields(examples):
    from app.schemas.meals import AnalyzedIngredient
    from app.schemas.recipes import RecipeSummary
    from app.schemas.recommendations import RecommendationCandidate
    expected = {
        MealAnalysisResponse: {"analysis_id", "model_version", "dish_name",
            "estimated_total_weight_g", "unidentified_weight_g", "ingredients", "nutrition", "nutrition_status", "warnings"},
        AnalyzedIngredient: {"ingredient_id", "name", "estimated_weight_g"},
        RecipeSummary: {"recipe_id", "name", "serving_weight_g"},
        RecommendationRequest: {"max_dishes", "limit", "current_nutrition", "target_nutrition", "nutrition_limits", "partial_nutrients"},
        RecommendationCandidate: {"rank", "score", "recipes", "total_nutrition"},
    }
    for model, keys in expected.items():
        assert set(model.model_fields) == keys
    assert RecommendationRequest().max_dishes == 3
    for model, payload, key in [
        (MealAnalysisResponse, examples["analysis"], "estimated_price_yen"),
        (AnalyzedIngredient, examples["analysis"]["ingredients"][0], "estimated_price_yen"),
        (RecipeDetailResponse, examples["recipe"], "price_yen"),
        (RecommendationRequest, examples["recommendation_request"], "budget_yen"),
        (RecommendationCandidate, examples["recommendation_response"]["recommendations"][0], "total_price_yen"),
        (RecommendationCandidate, examples["recommendation_response"]["recommendations"][0], "remaining_budget_yen"),
    ]:
        with pytest.raises(ValidationError):
            model.model_validate({**payload, key: 0})


@pytest.mark.parametrize("kind", ["missing", "other"])
def test_estimated_analysis_requires_complete_nutrients_and_no_other_weight(examples, kind):
    payload = examples["analysis"]
    payload["nutrition_status"] = "estimated"
    if kind == "other":
        payload["nutrition"] = dict.fromkeys(Nutrition.model_fields, 0.)
        payload["unidentified_weight_g"] = 1.
        payload["estimated_total_weight_g"] += 1.
    with pytest.raises(ValidationError):
        MealAnalysisResponse.model_validate(payload)

"""数値は手計算用の合成値。実在する食品の成分として利用しない。"""
import json

import pytest
from pydantic import ValidationError

from app.database.connection import database_connection, transaction
from app.database.initialization import initialize_database
from app.database.repositories import MasterRepository
from app.schemas.common import Nutrition
from app.services.analysis import calculate_analysis
from app.services.materials import IngredientPortion, ModelPrediction
from app.services.nutrition import calculate_nutrition


@pytest.fixture
def masters(tmp_path):
    path = tmp_path / "test.db"
    initialize_database(path)
    with database_connection(path, read_only=False) as connection:
        with transaction(connection):
            for index, identifier in enumerate(("test_a", "test_b")):
                code = f"0000{index}"
                connection.execute("INSERT INTO ingredients(ingredient_id,name_en,name_ja) VALUES(?,?,?)",
                                   (identifier, identifier, "合成材料"))
                connection.execute("INSERT INTO foods(food_code,food_group_code,food_name,cooking_state) VALUES(?,?,?,?)",
                                   (code, "00", "合成食品", "ゆで"))
                connection.execute("INSERT INTO ingredient_food_mappings VALUES(?,?,?,?,?)",
                                   (identifier, code, "direct", "テスト専用", 0))
                fields = tuple(Nutrition.model_fields)
                connection.execute(f"INSERT INTO food_nutrition(food_code,{','.join(fields)}) VALUES({','.join('?' for _ in range(20))})",
                                   (code, *([100.0] * 19)))
        yield MasterRepository(connection)


def portion(identifier="test_a", grams=60.0):
    return IngredientPortion(ingredient_id=identifier, estimated_weight_g=grams)


def prediction(items=None, other=0.0):
    items = items if items is not None else [{"ingredient_id": "test_a", "estimated_weight_g": 60.0, "confidence": .7}]
    return dict(model_version="1.1.0", dish_name=None, dish_confidence=None,
                estimated_total_weight_g=sum(i["estimated_weight_g"] for i in items)+other,
                unidentified_weight_g=other, ingredients=items)


def test_nineteen_nutrients_scaled_by_edible_grams_without_changing_units(masters):
    result = calculate_nutrition(masters, [portion(grams=25.0), portion("test_b", 50.0)])
    assert result.status == "estimated" and not result.partial_nutrients
    assert result.nutrition.model_dump() == dict.fromkeys(Nutrition.model_fields, 75.0)


def test_known_zero_and_missing_nutrients_are_distinct_and_missing_contributions_are_partial(masters):
    masters.connection.execute("UPDATE food_nutrition SET protein_g=NULL, energy_kcal=0 WHERE food_code='00000'")
    result = calculate_nutrition(masters, [portion(grams=50.0), portion("test_b", 50.0)])
    assert result.status == "partial" and result.nutrition.protein_g == 50.0
    assert result.nutrition.energy_kcal == 50.0
    assert result.partial_nutrients == ["protein_g"]
    single = calculate_nutrition(masters, [portion(grams=50.0)])
    assert single.nutrition.protein_g is None and single.nutrition.energy_kcal == 0.0


def test_trace_estimate_and_approximate_mapping_have_warnings(masters):
    masters.connection.execute("UPDATE food_nutrition SET value_flags_json=?", (json.dumps({
        "iron_mg": {"trace": True, "raw": "Tr"}, "fat_g": {"estimated": True, "raw": "(100)"}}),))
    masters.connection.execute("UPDATE ingredient_food_mappings SET mapping_type='approximate', notes='ゆでで近似'")
    result = calculate_nutrition(masters, [portion()])
    assert result.status == "estimated"
    assert any("NUTRIENT_TRACE_AS_ZERO" in w for w in result.warnings)
    assert any("NUTRIENT_ESTIMATED" in w for w in result.warnings)
    assert any("ゆでで近似" in w for w in result.warnings)


@pytest.mark.parametrize("other", [0.0, 25.0])
def test_unknown_ingredient_never_becomes_zero(masters, other):
    unknown = [portion("unknown")]
    nutrition = calculate_nutrition(masters, unknown, unidentified_weight_g=other)
    assert nutrition.status == "unavailable"
    assert all(v is None for v in nutrition.nutrition.model_dump().values())
    mixed = [portion(), *unknown]
    assert calculate_nutrition(masters, mixed).status == "partial"


def test_ml_other_weight_propagates_partial_without_rescaling_known_materials(masters):
    response = calculate_analysis(masters, prediction(other=40.0), analysis_id="test")
    assert response.estimated_total_weight_g == 100.0
    assert response.unidentified_weight_g == 40.0 and response.ingredients[0].estimated_weight_g == 60.0
    assert response.nutrition_status == "partial"
    assert response.nutrition.energy_kcal == 60.0
    assert response.model_version == "1.1.0" and response.dish_name == "食事"
    assert not masters.connection.in_transaction


def test_nonfinite_master_coefficients_never_reach_json(masters):
    masters.connection.execute("UPDATE food_nutrition SET protein_g=?", (float("inf"),))
    result = calculate_analysis(masters, prediction(), analysis_id="test")
    assert result.nutrition.protein_g is None
    assert "Infinity" not in result.model_dump_json()


@pytest.mark.parametrize("items,other", [([], 0.0), ([], 30.0), ([portion(grams=0.0)], 0.0)])
def test_empty_other_only_and_zero_weight_are_unavailable(masters, items, other):
    assert calculate_nutrition(masters, items, unidentified_weight_g=other).status == "unavailable"


@pytest.mark.parametrize("weight", [-1.0, float("nan"), float("inf"), True])
def test_invalid_weights_rejected_before_calculation(weight):
    with pytest.raises(ValidationError):
        portion(grams=weight)


def test_duplicate_ids_and_inconsistent_ml_weights_rejected(masters):
    with pytest.raises(ValueError):
        calculate_nutrition(masters, [portion(), portion()])
    bad = prediction();bad["estimated_total_weight_g"] += 5
    with pytest.raises(ValidationError):
        ModelPrediction.model_validate(bad)
    bad = prediction();bad["dish_name"] = "name"
    with pytest.raises(ValidationError):
        ModelPrediction.model_validate(bad)


def test_analysis_does_not_commit_or_rollback_callers_transaction(masters):
    with transaction(masters.connection):
        masters.connection.execute("UPDATE ingredients SET name_ja='変更' WHERE ingredient_id='test_a'")
        result = calculate_analysis(masters, prediction(), analysis_id="test")
        assert masters.connection.in_transaction
        assert result.ingredients[0].name == "変更"

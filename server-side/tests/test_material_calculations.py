"""数値は手計算用の合成値。実在する食品・商品価格として利用しない。"""
from datetime import date, datetime, timezone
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
from app.services.pricing import calculate_pricing

TODAY = date(2026, 12, 15)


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
                connection.execute("""INSERT INTO ingredient_prices VALUES(?,?,?,?,?,?,?,?,?,?)""",
                                   (identifier, 300, "gram", 1000.0, None, .8, .75,
                                    "合成価格・試験専用", int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000),
                                    json.dumps({"edible_basis": "テスト係数", "yield_basis": "テスト係数"})))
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
    price = calculate_pricing(masters, unknown, unidentified_weight_g=other, as_of=TODAY)
    assert nutrition.status == price.status == "unavailable"
    assert all(v is None for v in nutrition.nutrition.model_dump().values())
    assert price.estimated_price_yen is None and price.ingredient_prices == {"unknown": None}
    mixed = [portion(), *unknown]
    assert calculate_nutrition(masters, mixed).status == "partial"
    assert calculate_pricing(masters, mixed, as_of=TODAY).status == "partial"


def test_ml_other_weight_propagates_partial_without_rescaling_known_materials(masters):
    response = calculate_analysis(masters, prediction(other=40.0), analysis_id="test", as_of=TODAY)
    assert response.estimated_total_weight_g == 100.0
    assert response.unidentified_weight_g == 40.0 and response.ingredients[0].estimated_weight_g == 60.0
    assert response.nutrition_status == response.price_status == "partial"
    assert response.nutrition.energy_kcal == 60.0 and response.estimated_price_yen == 30
    assert response.model_version == "1.1.0" and response.dish_name is None
    assert not masters.connection.in_transaction


def test_gram_price_returns_to_purchase_weight_then_scales_package(masters):
    # 60g /(.8*.75)=100g purchased; 300yen/1000g ->30yen.
    result = calculate_pricing(masters, [portion()], as_of=TODAY)
    assert result.status == "estimated" and result.estimated_price_yen == 30
    assert result.ingredient_prices == {"test_a": 30}


def test_piece_price_and_cooking_yield_greater_than_one(masters):
    masters.connection.execute("UPDATE ingredient_prices SET unit_type='piece',unit_quantity=2,unit_weight_g=60,cooking_yield_ratio=2")
    # 96/(.8*2)=60g purchased, 2*60g/300yen ->150yen.
    assert calculate_pricing(masters, [portion(grams=96.0)], as_of=TODAY).estimated_price_yen == 150


def test_round_half_up_once_for_total_and_individually_for_display(masters):
    masters.connection.execute("UPDATE ingredient_prices SET price_yen=1,unit_quantity=100,edible_ratio=1,cooking_yield_ratio=1")
    result = calculate_pricing(masters, [portion(grams=50.0), portion("test_b", 50.0)], as_of=TODAY)
    assert result.ingredient_prices == {"test_a": 1, "test_b": 1}
    assert result.estimated_price_yen == 1 and any("PRICE_ROUNDING" in w for w in result.warnings)
    assert calculate_pricing(masters, [portion(grams=49.0)], as_of=TODAY).estimated_price_yen == 0


def test_missing_price_and_genuine_zero_price(masters):
    masters.connection.execute("DELETE FROM ingredient_prices WHERE ingredient_id='test_b'")
    masters.connection.execute("UPDATE ingredient_prices SET price_yen=0")
    result = calculate_pricing(masters, [portion(), portion("test_b")], as_of=TODAY)
    assert result.status == "partial" and result.estimated_price_yen == 0
    assert result.ingredient_prices == {"test_a": 0, "test_b": None}


def test_price_staleness_uses_period_not_recent_verification_date(masters):
    masters.connection.execute("UPDATE ingredient_prices SET remarks=?", (json.dumps({
        "period_end": "2025-10-31", "assumptions": ["追加調理なしを仮定"],
        "edible_basis": "試験", "yield_basis": "試験"}),))
    result = calculate_pricing(masters, [portion()], as_of=TODAY)
    assert result.status == "estimated"
    assert any("PRICE_STALE" in w for w in result.warnings)
    assert any("追加調理なし" in w for w in result.warnings)


def test_future_and_invalid_price_dates_are_not_used(masters):
    for date_value in ("2027-01-01", "invalid"):
        masters.connection.execute("UPDATE ingredient_prices SET remarks=?", (json.dumps({"period_end": date_value}),))
        assert calculate_pricing(masters, [portion()], as_of=TODAY).status == "unavailable"


def test_cooking_state_change_rejects_old_price_conversion(masters):
    masters.connection.execute("UPDATE ingredient_prices SET remarks=?", (json.dumps({"mapped_food_code": "different"}),))
    result = calculate_pricing(masters, [portion()], as_of=TODAY)
    assert result.estimated_price_yen is None
    assert any("PRICE_STATE_MISMATCH" in w for w in result.warnings)


def test_overflow_is_not_truncated_or_returned_as_small_partial_price(masters):
    result = calculate_pricing(masters, [portion(grams=1e308), portion("test_b")], as_of=TODAY)
    assert result.status == "unavailable" and result.estimated_price_yen is None
    assert result.ingredient_prices["test_b"] == 30


def test_sum_overflow_is_detected_even_when_each_price_is_in_range(masters):
    result = calculate_pricing(masters, [portion(grams=4_294_967_294.0),
                                         portion("test_b", 4_294_967_294.0)], as_of=TODAY)
    assert result.ingredient_prices == {"test_a": 2_147_483_647, "test_b": 2_147_483_647}
    assert result.status == "unavailable" and result.estimated_price_yen is None


def test_nonfinite_master_coefficients_never_reach_json(masters):
    masters.connection.execute("UPDATE ingredient_prices SET cooking_yield_ratio=?", (float("inf"),))
    masters.connection.execute("UPDATE food_nutrition SET protein_g=?", (float("inf"),))
    result = calculate_analysis(masters, prediction(), analysis_id="test", as_of=TODAY)
    assert result.price_status == "unavailable" and result.nutrition.protein_g is None
    assert "Infinity" not in result.model_dump_json()


@pytest.mark.parametrize("items,other", [([], 0.0), ([], 30.0), ([portion(grams=0.0)], 0.0)])
def test_empty_other_only_and_zero_weight_are_unavailable(masters, items, other):
    assert calculate_nutrition(masters, items, unidentified_weight_g=other).status == "unavailable"
    assert calculate_pricing(masters, items, unidentified_weight_g=other, as_of=TODAY).status == "unavailable"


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
        result = calculate_analysis(masters, prediction(), analysis_id="test", as_of=TODAY)
        assert masters.connection.in_transaction
        assert result.ingredients[0].name == "変更"

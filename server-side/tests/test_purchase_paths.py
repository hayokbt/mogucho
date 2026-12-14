"""単一材料の加工逆算。合成単価で購入重量と部分価格を手計算照合する。"""
from datetime import date
import json

import pytest
from pydantic import ValidationError

from app.database.connection import database_connection
from app.database.initialization import initialize_database
from app.database.repositories import MasterRepository
from app.materials.foods import upsert_rows
from app.materials.price_catalog import PriceBook, read_price_book
from app.materials.prices import _price_row
from app.services.materials import IngredientPortion
from app.services.nutrition import calculate_nutrition
from app.services.pricing import calculate_pricing


def book_data():
    return dict(version="fixture", period_end="2026-10-31", region="試験地域", region_code="00",
                period_label="2026年10月", tax="消費税込み", purchase_materials=[dict(
                    material_id="raw", name="試験購入材料", category="beef", variant="試験部位",
                    purchase_food_code="00000", edible_ratio=.8, edible_basis="合成係数",
                    assumptions=[], quotes=[dict(source_id="retail-prices", quote_code="0000",
                        expected_name="試験材料", quote_unit="100g", unit_quantity=100.0, notes="合成単価")])],
                processes=[dict(material_id="heated", name="加熱済み", parent_id="raw", yield_ratio=.5,
                                yield_basis="合成加熱歩留まり", assumptions=[]),
                           dict(material_id="finished", name="分離後", parent_id="heated", yield_ratio=.9,
                                yield_basis="合成分離歩留まり", assumptions=[])],
                bindings=[dict(ingredient_id="model_test", material_id="finished", notes="試験対応")])


def parse(data):
    return PriceBook.model_validate_json(json.dumps(data))


def test_recursive_path_reaches_purchase_material_and_multiplies_each_step_once():
    path = parse(book_data()).resolve("finished")
    assert path.purchase.material_id == "raw" and path.purchase.category == "beef"
    assert [step.material_id for step in path.steps] == ["finished", "heated"]
    assert path.yield_ratio == .45


@pytest.mark.parametrize("mutation", ["cycle", "missing_parent", "duplicate_material", "duplicate_binding"])
def test_invalid_material_graph_is_rejected(mutation):
    data = book_data()
    if mutation == "cycle":data["processes"][0]["parent_id"] = "finished"
    elif mutation == "missing_parent":data["processes"][0]["parent_id"] = "unknown"
    elif mutation == "duplicate_material":data["processes"][0]["material_id"] = "raw"
    else:data["bindings"].append(data["bindings"][0])
    with pytest.raises(ValidationError):parse(data)


@pytest.mark.parametrize("ratio", [0.0, -1.0, float("inf"), True])
def test_invalid_processing_yield_is_rejected(ratio):
    data = book_data();data["processes"][0]["yield_ratio"] = ratio
    with pytest.raises(ValidationError):parse(data)


def test_unknown_yield_keeps_the_raw_material_trace_without_a_fabricated_price():
    data = book_data();data["processes"][0]["yield_ratio"] = None
    book = parse(data);path = book.resolve("finished")
    assert path.yield_ratio is None and path.purchase.material_id == "raw"
    row, reason = _price_row("test", "finished", "試験", book, {}, {})
    assert row is None and "加工歩留まり" in reason


@pytest.mark.parametrize("omitted", [[], ["油・調味料（後続C06）"]])
def test_price_is_independent_of_nutrition_and_accounts_for_partial_components(tmp_path, omitted):
    data = book_data();data["processes"][1]["omitted_components"] = omitted
    book = parse(data);purchase = book.purchase_materials[0];option = purchase.quotes[0]
    quote = {"name": "試験材料", "unit": "100g", "value": 100}
    source = {"retail-prices": {"checked_on": "2026-12-15", "url": "https://example.test"}}
    row, reason = _price_row("model_test", "finished", "試験", book, {"raw": (option, quote)}, source)
    assert reason is None and row["edible_ratio"] == .8 and row["cooking_yield_ratio"] == .45
    path = tmp_path / "master.db";initialize_database(path)
    with database_connection(path, read_only=False) as connection:
        connection.execute("INSERT INTO ingredients(ingredient_id,name_en,name_ja) VALUES('model_test','test','試験')")
        upsert_rows(connection, "ingredient_prices", [row])
        portions = [IngredientPortion(ingredient_id="model_test", estimated_weight_g=36.0)]
        repo = MasterRepository(connection)
        assert calculate_nutrition(repo, portions).status == "unavailable"
        result = calculate_pricing(repo, portions, as_of=date(2026,12,15))
        # 36g/(.9*.5)/.8 = 100g購入、100円/100gなので100円。
        assert result.estimated_price_yen == 100
        assert result.status == ("partial" if omitted else "estimated")
        assert any("PRICE_COMPONENTS_DEFERRED" in w for w in result.warnings) == bool(omitted)


def test_actual_catalog_separates_meat_and_flour_types_and_merges_shared_beef_basis():
    book = read_price_book();bindings = {b.ingredient_id: b for b in book.bindings}
    root = lambda identifier: book.resolve(bindings[identifier].material_id).purchase
    assert root("beef").material_id == root("steak").material_id
    assert len({root(i).category for i in ("chicken", "beef", "pork")}) == 3
    assert root("chicken").material_id != root("chicken_thighs").material_id
    assert root("white_rice").material_id != root("brown_rice").material_id
    assert root("wheat_berry").material_id == "wheat_grain_raw"
    assert root("wheat_berry").category == "whole_grain"
    assert {p.material_id for p in book.purchase_materials if p.category == "wheat_flour"} == {
        "wheat_flour_weak", "wheat_flour_mixed", "wheat_flour_bread"}
    egg = book.resolve(bindings["egg_whites"].material_id)
    assert egg.purchase.material_id == "egg_whole_raw" and egg.yield_ratio == pytest.approx(.997*.69)

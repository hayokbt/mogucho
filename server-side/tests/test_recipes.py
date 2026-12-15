"""合成値で1人前の再計算・更新・公開可否を検証。実レシピの分量ではない。"""
from copy import deepcopy
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from fastapi.testclient import TestClient
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.database.connection import TABLES, database_connection, transaction
from app.database.initialization import initialize_database
from app.main import create_app
from app.recipes.catalog import RecipeCatalog
from app.recipes.rebuild import rebuild_recipe_database
from app.schemas.common import Nutrition

AS_OF = date(2026, 12, 15)


@pytest.fixture
def recipe_setup(tmp_path):
    database = tmp_path / "recipes.db";initialize_database(database)
    materials = []
    with database_connection(database, read_only=False) as connection, transaction(connection):
        for index, ident in enumerate(("price:test_a", "price:test_b")):
            name = "合成材料" + str(index);code = f"0000{index}"
            connection.execute("INSERT INTO ingredients VALUES(?,?,?,?,?,?,?,?)", (ident, ident, name, "server-pricing", ident, 1, 0, "試験"))
            connection.execute("INSERT INTO foods VALUES(?,?,?,?,?,?)", (code, "00", name, "ゆで", 20., "試験"))
            fields = list(Nutrition.model_fields)
            connection.execute(f"INSERT INTO food_nutrition(food_code,{','.join(fields)}) VALUES({','.join('?' for _ in range(20))})", (code, *([100.] * 19)))
            connection.execute("INSERT INTO ingredient_prices VALUES(?,?,?,?,?,?,?,?,?,?)", (ident, 300*(index+1), "gram", 1000., None, .8, .75,
                "試験単価", int(datetime(2026,12,1,tzinfo=timezone.utc).timestamp()*1000), json.dumps({"edible_basis":"試験", "yield_basis":"試験"})))
            materials.append(dict(ingredient_id=ident, name=name, expected_material_name=name, food_code=code,
                                  expected_food_name=name, mapping_type="direct", notes="試験用状態対応"))
    definition = dict(recipe_id="test_recipe", name="合成料理", serving_weight_g=90., serving_weight_note="材料状態gの和を標準とした試験値",
                      recipe_url="https://example.test/recipe", source_note="合成した試験用分量",
                      ingredients=[dict(ingredient_id="price:test_a",weight_g=60.,weight_basis="prepared"),
                                   dict(ingredient_id="price:test_b",weight_g=30.,weight_basis="prepared")])
    data = dict(version="test-v1", checked_on="2026-12-15", notes="試験", materials=materials, recipes=[definition])
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return database, catalog, data


def build(setup, **kwargs):
    database, catalog, _ = setup
    return rebuild_recipe_database(database, catalog_path=catalog, as_of=AS_OF, **kwargs)


def snapshot(database):
    with database_connection(database) as connection:
        return {table:[tuple(r) for r in connection.execute(f'SELECT * FROM "{table}" ORDER BY 1')] for table in TABLES}


def api(database):
    return TestClient(create_app(Settings(database_path=database)))


def test_per_serving_rebuild_matches_hand_calculation_and_is_repeatable(recipe_setup):
    database, _, _ = recipe_setup
    result = build(recipe_setup)
    assert (result["recipes"], result["active"], result["deferred"]) == (1,1,0)
    with database_connection(database) as connection:
        recipe = dict(connection.execute("SELECT * FROM recipes").fetchone())
        assert recipe["price_yen"] == 60 and recipe["serving_weight_g"] == 90
        assert recipe["price_checked_at"] > 1_000_000_000_000
        nutrition = dict(connection.execute("SELECT * FROM recipe_nutrition").fetchone())
        assert {field:nutrition[field] for field in Nutrition.model_fields} == dict.fromkeys(Nutrition.model_fields,90.)
        created = recipe["created_at"]
    build(recipe_setup)
    with database_connection(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM recipes").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM recipe_ingredients").fetchone()[0] == 2
        assert connection.execute("SELECT created_at FROM recipes").fetchone()[0] == created
        assert connection.execute("PRAGMA foreign_key_check").fetchone() is None


def test_detail_returns_contract_fields_materials_and_reference_url_without_ml(recipe_setup):
    database, _, _ = recipe_setup;build(recipe_setup)
    with api(database) as client:
        response = client.get("/api/v1/recipes/test_recipe")
        assert response.status_code == 200
        result = response.json()
        assert result["recipe_id"] == "test_recipe" and result["price_yen"] == 60
        assert len(result["nutrition"]) == 19 and result["nutrition"]["energy_kcal"] == 90
        assert result["recipe_url"] == "https://example.test/recipe"
        assert result["ingredients"][0]["weight_g"] == 60.0
        assert result["ingredients"][0]["weight_basis"] == "prepared"
        assert result["calculation_note"] == "合成した試験用分量"
        assert client.get("/api/v1/health").json()["model_loaded"] is False
        assert client.post("/api/v1/recipes/test_recipe").json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_missing_and_inactive_recipe_return_domain_404(recipe_setup):
    database, _, _ = recipe_setup;build(recipe_setup)
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("UPDATE recipes SET is_active=0")
    with api(database) as client:
        for identifier in ("unknown", "test_recipe", "' OR 1=1 --"):
            result = client.get("/api/v1/recipes/"+identifier)
            assert result.status_code == 404 and result.json()["error"]["code"] == "RECIPE_NOT_FOUND"


@pytest.mark.parametrize("kind", ["missing", "corrupt", "foreign"])
def test_database_not_ready_is_503_with_common_envelope(tmp_path, kind):
    path = tmp_path / "db.sqlite"
    if kind == "corrupt":path.write_bytes(b"broken")
    elif kind == "foreign":
        with sqlite3.connect(path) as connection:connection.execute("CREATE TABLE other(id INTEGER)")
    with api(path) as client:
        response = client.get("/api/v1/recipes/any")
        assert response.status_code == 503 and response.json()["error"]["code"] == "DATABASE_NOT_READY"
        assert "sqlite" not in response.json()["error"]["message"]
    if kind == "missing":assert not path.exists()


def test_empty_valid_database_has_recipe_not_found(recipe_setup):
    database, _, _ = recipe_setup
    with api(database) as client:
        response = client.get("/api/v1/recipes/unknown")
        assert response.status_code == 404 and response.json()["error"]["code"] == "RECIPE_NOT_FOUND"


def test_price_update_requires_rebuild_and_is_reflected_afterward(recipe_setup):
    database, _, _ = recipe_setup;build(recipe_setup)
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("UPDATE ingredient_prices SET price_yen=600 WHERE ingredient_id='price:test_a'")
    with api(database) as client:
        assert client.get("/api/v1/recipes/test_recipe").status_code == 503
        build(recipe_setup)
        assert client.get("/api/v1/recipes/test_recipe").json()["price_yen"] == 90


def test_nutrition_partial_contributions_are_null_in_public_detail(recipe_setup):
    database, _, _ = recipe_setup
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("UPDATE food_nutrition SET protein_g=NULL WHERE food_code='00000'")
    report = build(recipe_setup)
    assert report["results"][0]["nutrition_status"] == "partial"
    with api(database) as client:
        result = client.get("/api/v1/recipes/test_recipe").json()
        assert result["nutrition"]["protein_g"] is None
        assert result["nutrition"]["energy_kcal"] == 90.
    with database_connection(database) as connection:
        source = json.loads(connection.execute("SELECT nutrition_source FROM recipe_nutrition").fetchone()[0])
        assert source["known_totals"]["protein_g"] == 30.


def test_missing_price_does_not_create_zero_yen_recipe(recipe_setup):
    database, _, _ = recipe_setup
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("DELETE FROM ingredient_prices WHERE ingredient_id='price:test_b'")
    result = build(recipe_setup)
    assert result["active"] == 0 and result["deferred"] == 1
    with database_connection(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM recipes").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM recipe_ingredients").fetchone()[0] == 0


def test_partial_price_deactivates_existing_recipe_and_preserves_last_full_cache(recipe_setup):
    database, _, _ = recipe_setup;build(recipe_setup)
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("UPDATE ingredient_prices SET price_yen=900,remarks=? WHERE ingredient_id='price:test_b'",
                           (json.dumps({"cost_complete":False,"omitted_components":["oil"]}),))
    result = build(recipe_setup)
    assert result["results"][0]["price_status"] == "partial" and result["results"][0]["price_yen"] == 75
    with database_connection(database) as connection:
        row = connection.execute("SELECT price_yen,is_active FROM recipes").fetchone()
        assert tuple(row) == (60,0)
    with api(database) as client:assert client.get("/api/v1/recipes/test_recipe").status_code == 404


def test_require_complete_rolls_back_all_writes(recipe_setup):
    database, _, _ = recipe_setup
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("DELETE FROM ingredient_prices WHERE ingredient_id='price:test_b'")
    before = snapshot(database)
    with pytest.raises(ValueError,match="取り消"):
        build(recipe_setup,require_complete=True)
    assert snapshot(database) == before


def test_removed_owned_recipe_is_retired_and_custom_recipe_is_preserved(recipe_setup):
    database, catalog, data = recipe_setup
    second = deepcopy(data["recipes"][0]);second["recipe_id"] = "second"
    data["recipes"].append(second);catalog.write_text(json.dumps(data));build(recipe_setup)
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("INSERT INTO recipes VALUES('custom','独自',1,2,'https://example.test',0,1,0,0)")
    data["recipes"].pop();catalog.write_text(json.dumps(data));build(recipe_setup)
    with database_connection(database) as connection:
        assert connection.execute("SELECT is_active FROM recipes WHERE recipe_id='second'").fetchone()[0] == 0
        assert connection.execute("SELECT is_active FROM recipes WHERE recipe_id='custom'").fetchone()[0] == 1


def test_custom_recipe_id_collision_is_rejected_before_modification(recipe_setup):
    database, _, _ = recipe_setup
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("INSERT INTO recipes VALUES('test_recipe','独自',1,2,'https://example.test',0,1,0,0)")
    before = snapshot(database)
    with pytest.raises(ValueError,match="衝突"):build(recipe_setup)
    assert snapshot(database) == before


def test_late_failure_rolls_back_preceding_recipe_writes(recipe_setup, monkeypatch):
    from app.recipes import rebuild
    database, catalog, data = recipe_setup;build(recipe_setup)
    second = deepcopy(data["recipes"][0]);second["recipe_id"] = "second"
    data["recipes"].append(second);data["recipes"][0]["name"] = "変更後"
    catalog.write_text(json.dumps(data));before = snapshot(database)
    original = rebuild.upsert_rows
    def fail_second(connection, table, rows):
        if table == "recipe_nutrition" and rows[0]["recipe_id"] == "second":raise sqlite3.IntegrityError("test failure")
        return original(connection,table,rows)
    monkeypatch.setattr(rebuild,"upsert_rows",fail_second)
    with pytest.raises(sqlite3.IntegrityError):build(recipe_setup)
    assert snapshot(database) == before


@pytest.mark.parametrize("kind", ["duplicate_recipe", "duplicate_material", "unknown_material", "zero_weight", "invalid_url", "wrong_state"])
def test_bad_catalog_does_not_change_database(recipe_setup, kind):
    database, catalog, data = recipe_setup
    if kind == "duplicate_recipe":data["recipes"].append(data["recipes"][0])
    elif kind == "duplicate_material":data["recipes"][0]["ingredients"].append(data["recipes"][0]["ingredients"][0])
    elif kind == "unknown_material":data["recipes"][0]["ingredients"][0]["ingredient_id"] = "missing"
    elif kind == "zero_weight":data["recipes"][0]["ingredients"][0]["weight_g"] = 0
    elif kind == "invalid_url":data["recipes"][0]["recipe_url"] = "file:///tmp/secret"
    else:data["materials"][0]["expected_material_name"] = "別の材料状態"
    catalog.write_text(json.dumps(data));before = snapshot(database)
    with pytest.raises(ValueError):build(recipe_setup)
    assert snapshot(database) == before


def test_raw_input_and_finished_serving_weights_are_independent(recipe_setup):
    database,catalog,data = recipe_setup
    data["recipes"][0]["serving_weight_g"] = 70.
    data["recipes"][0]["ingredients"][0]["weight_basis"] = "raw_input"
    catalog.write_text(json.dumps(data));build(recipe_setup)
    with api(database) as client:
        result = client.get("/api/v1/recipes/test_recipe").json()
        assert result["serving_weight_g"] == 70 and result["ingredients"][0]["weight_g"] == 60
        assert result["ingredients"][0]["weight_basis"] == "raw_input"


def test_cli_can_run_from_another_working_directory(recipe_setup,tmp_path):
    database,catalog,_ = recipe_setup
    script = Path(__file__).resolve().parents[1] / "scripts/rebuild_recipes.py"
    result = subprocess.run([sys.executable,str(script),"--db",str(database),"--catalog",str(catalog),
                             "--as-of","2026-12-15","--require-complete"],cwd=tmp_path,capture_output=True,text=True)
    assert result.returncode == 0,result.stderr
    assert json.loads(result.stdout)["active"] == 1
    with database_connection(database) as connection:
        assert connection.execute("SELECT source_url FROM dataset_metadata WHERE dataset_id='recipe-catalog'").fetchone()[0] == catalog.as_uri()


def test_wholly_unknown_nutrition_remains_null_with_a_known_price(recipe_setup):
    database,_,_ = recipe_setup
    with database_connection(database,read_only=False) as connection, transaction(connection):
        fields = ','.join(f'{field}=NULL' for field in Nutrition.model_fields)
        connection.execute(f'UPDATE food_nutrition SET {fields}')
    report = build(recipe_setup)
    assert report["active"] == 1 and report["results"][0]["nutrition_status"] == "unavailable"
    with api(database) as client:
        result = client.get("/api/v1/recipes/test_recipe").json()
        assert result["price_yen"] == 60 and all(v is None for v in result["nutrition"].values())


def test_known_zero_price_is_active_and_distinct_from_missing_price(recipe_setup):
    database,_,_ = recipe_setup
    with database_connection(database,read_only=False) as connection, transaction(connection):
        connection.execute('UPDATE ingredient_prices SET price_yen=0')
    assert build(recipe_setup)["active"] == 1
    with api(database) as client:assert client.get("/api/v1/recipes/test_recipe").json()["price_yen"] == 0


def test_incomplete_active_cache_returns_database_not_ready(recipe_setup):
    database,_,_ = recipe_setup;build(recipe_setup)
    with database_connection(database,read_only=False) as connection, transaction(connection):
        connection.execute('DELETE FROM recipe_nutrition')
    with api(database) as client:
        response = client.get("/api/v1/recipes/test_recipe")
        assert response.status_code == 503 and response.json()["error"]["code"] == "DATABASE_NOT_READY"


def test_recipe_id_length_validation_uses_common_error_envelope(recipe_setup):
    database,_,_ = recipe_setup
    with api(database) as client:
        response = client.get("/api/v1/recipes/"+'a'*129)
        assert response.status_code == 422 and response.json()["error"]["code"] == "VALIDATION_ERROR"

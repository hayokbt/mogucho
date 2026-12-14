import csv
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from app.config import Settings
from app.database.connection import (
    TABLES, connect_database, database_connection, database_is_ready, transaction, validate_database,
)
from app.database.initialization import initialize_database
from app.database.repositories import MasterRepository
from app.schemas.common import Nutrition


def write_csv(folder: Path, table: str, rows: list[dict]):
    folder.mkdir(exist_ok=True)
    with (folder / f"{table}.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def seeds(tmp_path):
    folder = tmp_path / "seed"
    data = {
        "foods": [{"food_code": "00123", "food_group_code": "01", "food_name": "テスト用食品"}],
        "food_nutrition": [{"food_code": "00123", "energy_kcal": "0", "protein_g": "", "value_flags_json": '{"energy_kcal":"trace"}'}],
        "ingredients": [{"ingredient_id": "test_ingredient", "name_en": "test food", "name_ja": "テスト材料", "is_model_supported": "1"}],
        "ingredient_food_mappings": [{"ingredient_id": "test_ingredient", "food_code": "00123", "mapping_type": "direct", "updated_at": "0"}],
        "ingredient_prices": [{"ingredient_id": "test_ingredient", "price_yen": "100", "unit_type": "piece", "unit_quantity": "2",
                               "unit_weight_g": "60", "edible_ratio": "0.8", "cooking_yield_ratio": "1.2", "price_source": "テスト出典", "price_checked_at": "0"}],
        "recipes": [{"recipe_id": "test_recipe", "name": "テスト料理", "serving_weight_g": "100", "price_yen": "150",
                     "recipe_url": "https://example.com/recipe", "created_at": "0", "updated_at": "0"}],
        "recipe_ingredients": [{"recipe_id": "test_recipe", "ingredient_id": "test_ingredient", "weight_g": "100"}],
        "recipe_nutrition": [{"recipe_id": "test_recipe", "energy_kcal": "10", "nutrition_source": "テスト用計算値"}],
        "dataset_metadata": [{"dataset_id": "test", "dataset_name": "テストデータ", "version": "test-v1", "source_url": "https://example.com", "imported_at": "0"}],
    }
    for table, rows in data.items():
        write_csv(folder, table, rows)
    return folder


@pytest.fixture
def database(tmp_path, seeds):
    path = tmp_path / "master.db"
    initialize_database(path, seed_dir=seeds)
    with database_connection(path, read_only=False) as connection:
        yield connection


def test_empty_database_has_only_nine_tables_and_no_fabricated_data(tmp_path):
    path = tmp_path / "new/master.db"
    assert initialize_database(path) == dict.fromkeys(TABLES, 0)
    assert database_is_ready(path)
    with database_connection(path) as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert {row[1] for row in connection.execute("PRAGMA table_info(food_nutrition)") if row[1] not in {"food_code", "value_flags_json"}} == set(Nutrition.model_fields)


def test_seed_import_preserves_leading_zeros_nulls_flags_and_links(database):
    repo = MasterRepository(database)
    assert repo.counts() == dict.fromkeys(TABLES, 1)
    food = repo.get_food_for_ingredient("test_ingredient")
    assert food["food_code"] == "00123" and food["food_group_code"] == "01"
    nutrient = repo.get_food_nutrition("00123")
    assert nutrient["energy_kcal"] == 0 and nutrient["protein_g"] is None
    assert json.loads(nutrient["value_flags_json"])["energy_kcal"] == "trace"
    assert repo.get_ingredient_price("test_ingredient")["price_yen"] == 100
    assert repo.get_recipe("test_recipe")["price_yen"] == 150
    assert repo.get_recipe_nutrition("test_recipe")["energy_kcal"] == 10
    assert len(repo.get_recipe_ingredients("test_recipe")) == 1
    assert len(repo.list_active_recipes()) == 1
    assert repo.get_ingredient("' OR 1=1 --") is None
    assert repo.get_recipe("missing") is None


@pytest.mark.parametrize("field", list(Nutrition.model_fields))
def test_negative_food_nutrients_rejected(database, field):
    with pytest.raises(sqlite3.IntegrityError):
        database.execute(f'UPDATE food_nutrition SET "{field}" = -1')


@pytest.mark.parametrize("sql", [
    "UPDATE ingredient_prices SET price_yen = -1",
    "UPDATE ingredient_prices SET price_yen = 2147483648",
    "UPDATE ingredient_prices SET unit_type = 'kg'",
    "UPDATE ingredient_prices SET unit_quantity = 0",
    "UPDATE ingredient_prices SET unit_weight_g = NULL",
    "UPDATE ingredient_prices SET edible_ratio = 0",
    "UPDATE ingredient_prices SET edible_ratio = 1.1",
    "UPDATE ingredient_prices SET cooking_yield_ratio = 0",
    "UPDATE ingredient_food_mappings SET mapping_type = 'guessed'",
    "UPDATE ingredient_food_mappings SET food_code = 'missing'",
    "UPDATE ingredients SET is_active = 2",
    "UPDATE recipes SET price_yen = -1",
    "UPDATE recipes SET price_yen = 2147483648",
    "UPDATE recipes SET recipe_url = 'file:///tmp/recipe'",
    "UPDATE recipe_ingredients SET weight_g = -1",
    "UPDATE recipe_nutrition SET energy_kcal = -1",
    "UPDATE ingredient_prices SET price_yen = 1.5",
    "DELETE FROM foods WHERE food_code = '00123'",
    "DELETE FROM ingredients WHERE ingredient_id = 'test_ingredient'",
])
def test_check_foreign_key_and_type_constraints(database, sql):
    with pytest.raises(sqlite3.IntegrityError):
        database.execute(sql)


def test_cascades_remove_only_owned_children(database):
    with transaction(database):
        database.execute("DELETE FROM recipes WHERE recipe_id = 'test_recipe'")
        assert MasterRepository(database).get_recipe_ingredients("test_recipe") == []
        assert MasterRepository(database).get_recipe_nutrition("test_recipe") is None
        database.execute("DELETE FROM ingredients WHERE ingredient_id = 'test_ingredient'")
        assert database.execute("SELECT COUNT(*) FROM ingredient_food_mappings").fetchone()[0] == 0
        assert database.execute("SELECT COUNT(*) FROM ingredient_prices").fetchone()[0] == 0
        database.execute("DELETE FROM foods WHERE food_code = '00123'")
        assert database.execute("SELECT COUNT(*) FROM food_nutrition").fetchone()[0] == 0


def test_transaction_rolls_back_first_write_on_second_failure(database):
    with pytest.raises(sqlite3.IntegrityError):
        with transaction(database):
            database.execute("UPDATE recipes SET name = '変更後'")
            database.execute("UPDATE recipes SET price_yen = -1")
    assert MasterRepository(database).get_recipe("test_recipe")["name"] == "テスト料理"


def test_existing_database_is_never_overwritten(tmp_path):
    path = tmp_path / "existing.db"
    path.write_bytes(b"existing-data")
    with pytest.raises(FileExistsError):
        initialize_database(path)
    assert path.read_bytes() == b"existing-data"


@pytest.mark.parametrize("failure", ["foreign_key", "unknown_file", "bad_column", "infinite", "duplicate_header"])
def test_failed_seed_import_removes_new_database_without_touching_sources(tmp_path, seeds, failure):
    path = tmp_path / "failed.db"
    if failure == "foreign_key":
        write_csv(seeds, "ingredient_food_mappings", [{"ingredient_id": "unknown", "food_code": "00123", "mapping_type": "direct", "updated_at": "0"}])
    elif failure == "unknown_file":
        (seeds / "typo.csv").write_text("unknown\n1\n")
    elif failure == "bad_column":
        write_csv(seeds, "foods", [{"food_cod": "00123"}])
    elif failure == "infinite":
        write_csv(seeds, "food_nutrition", [{"food_code": "00123", "energy_kcal": "inf"}])
    else:
        (seeds / "foods.csv").write_text("food_code,food_code\n00123,00123\n")
    original = (seeds / "foods.csv").read_bytes()
    with pytest.raises(ValueError):
        initialize_database(path, seed_dir=seeds)
    assert not path.exists()
    assert (seeds / "foods.csv").read_bytes() == original


def test_connections_do_not_create_missing_db_and_default_to_read_only(tmp_path):
    path = tmp_path / "missing.db"
    assert not database_is_ready(path)
    assert not path.exists()
    with pytest.raises(sqlite3.OperationalError):
        connect_database(path, read_only=False)
    assert not path.exists()
    initialize_database(path)
    with database_connection(path) as connection:
        with pytest.raises(sqlite3.OperationalError):
            connection.execute("DELETE FROM foods")


def test_health_reports_schema_readiness_without_loading_ml(app):
    from fastapi.testclient import TestClient
    path = app.state.settings.database_path
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json()["status"] == "scaffold"
        initialize_database(path)
        response = client.get("/api/v1/health").json()
        assert response == {"status": "degraded", "model_loaded": False, "database_ready": True, "model_version": None}


def test_wrong_version_and_corrupt_db_are_not_ready(tmp_path):
    path = tmp_path / "master.db"
    initialize_database(path)
    with database_connection(path, read_only=False) as connection:
        connection.execute("PRAGMA user_version = 999")
        with pytest.raises(ValueError):
            validate_database(connection)
    assert not database_is_ready(path)
    path.write_bytes(b"not-a-database")
    assert not database_is_ready(path)


def test_readiness_rejects_same_version_with_missing_nutrient_column(tmp_path):
    path = tmp_path / "incomplete.db"
    initialize_database(path)
    with database_connection(path, read_only=False) as connection:
        connection.execute("ALTER TABLE food_nutrition DROP COLUMN vitamin_e_mg")
    assert not database_is_ready(path)


def test_cli_works_from_different_directory_and_refuses_repeat(tmp_path, seeds):
    script = Path(__file__).resolve().parents[1] / "scripts/init_db.py"
    command = [sys.executable, str(script), "--db", str(tmp_path / "cli.db"), "--seed-dir", str(seeds)]
    first = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout)["tables"]["foods"] == 1
    second = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
    assert second.returncode != 0
    assert "初期化できませんでした" in second.stderr


def test_env_paths_are_anchored_to_server_root(monkeypatch):
    from app.config import SERVER_ROOT
    monkeypatch.setenv("MOGUCHO_DB_PATH", "data/test.db")
    monkeypatch.setenv("MOGUCHO_MODEL_DIR", "models/example")
    settings = Settings.from_env()
    assert settings.database_path == SERVER_ROOT / "data/test.db"
    assert settings.model_directory == SERVER_ROOT / "models/example"

"""固定配合の実計算・欠損・更新・取込失敗の原子性を検証する。"""
import json

import pytest

from app.database.connection import database_connection, transaction
from app.database.initialization import initialize_database
from app.materials.catalog import read_catalog, import_catalog
from app.schemas.common import Nutrition
from app.database.repositories import MasterRepository
from app.services.nutrition import calculate_nutrition
from app.services.materials import IngredientPortion


def source_database(path):
    catalog = read_catalog()
    initialize_database(path)
    foods = {}
    for item in catalog.ingredients:
        if not item.components:
            foods[item.food_code] = item.expected_food_name
        for component in item.components:
            foods[component.food_code] = component.expected_food_name
    with database_connection(path, read_only=False) as connection, transaction(connection):
        for code, name in foods.items():
            connection.execute('INSERT INTO foods VALUES(?,?,?,?,?,?)', (code, code[:2], name, '試験', 0, None))
            fields = ','.join(Nutrition.model_fields)
            connection.execute(f'INSERT INTO food_nutrition(food_code,{fields}) VALUES({",".join("?" for _ in range(20))})', (code, *([100.] * 19)))
        import_catalog(connection, catalog)
    return catalog


def test_fixed_absorbed_water_and_composite_ratios_apply_to_served_weight(tmp_path):
    database = tmp_path / 'master.db'
    source_database(database)
    with database_connection(database) as connection:
        repo = MasterRepository(connection)
        quinoa = calculate_nutrition(repo, [IngredientPortion(ingredient_id='quinoa', estimated_weight_g=200.)])
        assert quinoa.nutrition.energy_kcal == 70.  # 35g grain per served 100g; remaining 65g water
        pizza = calculate_nutrition(repo, [IngredientPortion(ingredient_id='pizza', estimated_weight_g=200.)])
        assert pizza.nutrition.energy_kcal == 200.
        assert any('APPROXIMATE_FOOD:pizza' in warning for warning in pizza.warnings)


def test_source_change_refreshes_fixed_values_and_missing_is_not_zero(tmp_path):
    database = tmp_path / 'master.db'
    catalog = source_database(database)
    with database_connection(database, read_only=False) as connection, transaction(connection):
        connection.execute("UPDATE food_nutrition SET energy_kcal=200, vitamin_c_mg=NULL WHERE food_code='01167'")
        import_catalog(connection, catalog)
        row = connection.execute("SELECT * FROM food_nutrition WHERE food_code='hackathon:quinoa'").fetchone()
        assert row['energy_kcal'] == 70.
        assert row['vitamin_c_mg'] is None
        assert json.loads(row['value_flags_json'])['vitamin_c_mg']['missing']


def test_failed_component_import_rolls_back_generated_foods(tmp_path):
    database = tmp_path / 'master.db'
    catalog = source_database(database)
    with database_connection(database, read_only=False) as connection:
        before = list(connection.execute('SELECT * FROM food_nutrition ORDER BY food_code'))
        bad = catalog.model_copy(deep=True)
        next(item for item in bad.ingredients if item.ingredient_id == 'quinoa').components[0].expected_food_name = 'wrong'
        with pytest.raises(ValueError, match='配合食品番号'), transaction(connection):
            import_catalog(connection, bad)
        assert [tuple(r) for r in connection.execute('SELECT * FROM food_nutrition ORDER BY food_code')] == [tuple(r) for r in before]

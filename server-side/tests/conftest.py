from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.database.connection import database_connection, transaction
from app.database.initialization import initialize_database
from app.main import create_app
from app.materials.catalog import read_catalog
from app.schemas.common import Nutrition


@pytest.fixture
def app(tmp_path: Path):
    return create_app(Settings(database_path=tmp_path / "master.db"))


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client


# 合成した材料・料理。実マスター/利用者DBは変更しない。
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


@pytest.fixture
def model_bundle(tmp_path, monkeypatch):
    directory = tmp_path / 'model'
    directory.mkdir()
    rows = [dict(index=item.index, ingredient_id=item.ingredient_id) for item in read_catalog().ingredients]
    config = dict(model_version='test-model', num_ingredients=55, label_version='v1', weight_scale_g=100.,
                  input=dict(color='RGB', size_hw=[288, 384], normalize_mean=[.485, .456, .406],
                             normalize_std=[.229, .224, .225]))
    (directory / 'model_config.json').write_text(json.dumps(config))
    (directory / 'ingredient_labels.json').write_text(json.dumps(dict(label_version='v1', ingredients=rows)))
    (directory / 'model_weights.pth').write_bytes(b'test-only')
    calls = []
    prediction = dict(model_version='test-model', dish_name=None, dish_confidence=None,
                      estimated_total_weight_g=150., unidentified_weight_g=0.,
                      ingredients=[dict(ingredient_id='white_rice', confidence=.9, estimated_weight_g=150.)])

    class Predictor:
        def __init__(self, path, device):
            calls.append(('load', path, device))
            self.model_version = 'test-model'
            self.ingredient_ids = [row['ingredient_id'] for row in sorted(rows, key=lambda row: row['index'])]

        def predict(self, image):
            assert image.mode == 'RGB'
            calls.append(('predict', image.size))
            return deepcopy(prediction)

    monkeypatch.setitem(sys.modules, 'food_ml.preprocessing', SimpleNamespace(
        IMAGE_SIZE=(288, 384), IMAGENET_MEAN=[.485, .456, .406], IMAGENET_STD=[.229, .224, .225], WEIGHT_SCALE_G=100.))
    monkeypatch.setitem(sys.modules, 'food_ml.inference', SimpleNamespace(IngredientPredictor=Predictor))
    class AcceptedFood:
        def __init__(self, directory): pass
        def require_food(self, image): pass
    monkeypatch.setattr('app.services.inference.FoodDetector', AcceptedFood)
    return directory, config, rows, calls, prediction

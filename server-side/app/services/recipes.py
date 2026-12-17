"""料理詳細の読取。GETでは再計算や外部URLへのアクセスを行わない。"""
import json
from pathlib import Path
import sqlite3

from pydantic import ValidationError

from app.database.connection import database_connection, validate_database
from app.database.repositories import MasterRepository
from app.recipes.snapshot import SOURCE_KIND, input_signature
from app.schemas.common import Nutrition
from app.schemas.errors import ApiError
from app.schemas.recipes import RecipeDetailResponse, RecipeIngredientResponse


def get_recipe_detail(database: Path, recipe_id: str) -> RecipeDetailResponse:
    try:
        with database_connection(database) as connection:
            connection.execute("BEGIN")
            validate_database(connection)
            repository = MasterRepository(connection)
            recipe = repository.get_recipe(recipe_id)
            if recipe is None or not recipe["is_active"]:
                raise ApiError("RECIPE_NOT_FOUND", "料理が見つからないか、現在利用できません。")
            return recipe_detail_from_repository(repository, recipe)
    except ApiError:
        raise
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, ValidationError) as error:
        raise ApiError("DATABASE_NOT_READY", "料理データの準備ができていません。再計算を確認してください。") from error


def recipe_detail_from_repository(repository: MasterRepository, recipe: dict) -> RecipeDetailResponse:
    """同一スナップショット内でキャッシュ鮮度と公開値を検証する。推薦と詳細で共用。"""
    nutrition = repository.get_recipe_nutrition(recipe["recipe_id"])
    if nutrition is None or not any(nutrition[field] is not None for field in Nutrition.model_fields):
        raise ValueError("料理栄養がありません")
    source = json.loads(nutrition["nutrition_source"])
    if not isinstance(source, dict):
        raise ValueError("料理栄養の計算記録が不正です")
    components = repository.get_recipe_ingredients(recipe["recipe_id"])
    if source.get("type") == SOURCE_KIND:
        if source.get("input_signature") != input_signature(repository, components):
            raise ValueError("材料更新後の料理再計算が必要です")
        items = source.get("components")
        if not isinstance(items, list):
            raise ValueError("料理材料の状態情報がありません")
        ingredients = [RecipeIngredientResponse.model_validate({k: item[k] for k in
            ("ingredient_id", "name", "weight_g", "weight_basis")}) for item in items]
    else:
        raise ValueError("料理栄養キャッシュの再計算が必要です")
    return RecipeDetailResponse(
        **{field: recipe[field] for field in ("recipe_id", "name", "serving_weight_g", "recipe_url")},
        nutrition=Nutrition(**{field: nutrition[field] for field in Nutrition.model_fields}),
        ingredients=ingredients, calculation_note=source.get("source_note"))

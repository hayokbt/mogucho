"""画像→検証済みML出力→栄養付き応答。画像・解析結果を保存しない。"""
from pathlib import Path
import sqlite3
from uuid import uuid4

from app.database.connection import database_connection, validate_database
from app.database.repositories import MasterRepository
from app.schemas.errors import ApiError
from app.schemas.meals import AnalyzedIngredient, MealAnalysisResponse
from app.services.materials import ModelPrediction, unique_warnings
from app.services.images import decode_image
from app.services.inference import InferenceService
from app.services.nutrition import calculate_nutrition


def analyze_image(database: Path, inference: InferenceService, data: bytes | bytearray,
                  image_format: str) -> MealAnalysisResponse:
    with decode_image(data, image_format) as image:
        inference.require_ready()
        prediction = inference.predict(image)
    try:
        with database_connection(database) as connection:
            connection.execute("BEGIN")
            validate_database(connection)
            repository = MasterRepository(connection)
            inference.validate_master(repository)
            return calculate_analysis(repository, prediction, analysis_id=str(uuid4()))
    except (OSError, sqlite3.Error, ValueError) as error:
        raise ApiError("DATABASE_NOT_READY", "栄養マスターの準備ができていません。") from error


def calculate_analysis(repository: MasterRepository, prediction: dict | ModelPrediction, *,
                       analysis_id: str) -> MealAnalysisResponse:
    prediction = ModelPrediction.model_validate(prediction)
    # 複数のSELECTの途中にマスター取込が完了しても、1つの応答は同じDB版から計算。
    connection = repository.connection
    own_transaction = not connection.in_transaction
    if own_transaction:
        connection.execute("BEGIN")
    try:
        nutrition = calculate_nutrition(repository, prediction.ingredients,
                                        unidentified_weight_g=prediction.unidentified_weight_g)
        ingredients = []
        for item in prediction.ingredients:
            master = repository.get_ingredient(item.ingredient_id)
            ingredients.append(AnalyzedIngredient(**item.model_dump(exclude={"confidence"}),
                name=master["name_ja"] if master else item.ingredient_id))
        return MealAnalysisResponse(
            **prediction.model_dump(exclude={"ingredients", "dish_name", "dish_confidence"}),
            dish_name="食事", analysis_id=analysis_id,
            ingredients=ingredients, nutrition=nutrition.nutrition, nutrition_status=nutrition.status,
            warnings=unique_warnings(nutrition.warnings))
    finally:
        if own_transaction:
            connection.rollback()  # 読取スナップショットのみ。呼出側の書込は確定しない。

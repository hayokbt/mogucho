"""C08から利用するML辞書→栄養付き応答の組立。HTTP・推論呼出しはC08/C07。"""
from app.database.repositories import MasterRepository
from app.schemas.meals import AnalyzedIngredient, MealAnalysisResponse
from app.services.materials import ModelPrediction, unique_warnings
from app.services.nutrition import calculate_nutrition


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
            ingredients.append(AnalyzedIngredient(**item.model_dump(),
                name=master["name_ja"] if master else item.ingredient_id))
        return MealAnalysisResponse(
            **prediction.model_dump(exclude={"ingredients"}), analysis_id=analysis_id,
            ingredients=ingredients, nutrition=nutrition.nutrition, nutrition_status=nutrition.status,
            warnings=unique_warnings(nutrition.warnings))
    finally:
        if own_transaction:
            connection.rollback()  # 読取スナップショットのみ。呼出側の書込は確定しない。

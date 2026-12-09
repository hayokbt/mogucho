"""担当B: 材料認識・重量推定。

サーバー側の使い方:
    import food_ml
    food_ml.load_model("server-side/models/ingredient_model/v1.0.0")  # 起動時に1回
    result = food_ml.predict(image)
"""
from food_ml.contracts import IngredientPrediction, PredictionResult
from food_ml.inference import get_model_version, is_model_loaded, load_model, predict, predict_dummy

__all__ = ["predict", "load_model", "is_model_loaded", "get_model_version", "predict_dummy",
           "PredictionResult", "IngredientPrediction"]

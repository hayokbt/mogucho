"""担当B: 材料認識・重量推定。サーバー側は `from food_ml import predict` で使う。"""
from food_ml.contracts import IngredientPrediction, PredictionResult
from food_ml.inference import predict

__all__ = ["predict", "PredictionResult", "IngredientPrediction"]

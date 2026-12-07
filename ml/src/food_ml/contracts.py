"""担当B（Cと合意）: predictの戻り値の型。

定義はdocs/contracts/ml.mdと基本設計v1.1 p.6を参照。
材料IDの意味をモデル更新で変えない。
"""
from typing import TypedDict


class IngredientPrediction(TypedDict):
    ingredient_id: str          # 材料の安定したID（例: "food_001"）
    confidence: float           # 存在スコア 0.0〜1.0（重量精度の確率ではない）
    estimated_weight_g: float   # 推定重量（グラム）


class PredictionResult(TypedDict):
    model_version: str
    dish_name: str | None            # 料理名（推定できなければ None）
    dish_confidence: float | None
    estimated_total_weight_g: float  # = 材料の重量合計 + unidentified_weight_g
    unidentified_weight_g: float     # 学習対象外の「その他」の重量
    ingredients: list[IngredientPrediction]

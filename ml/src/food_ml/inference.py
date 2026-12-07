"""担当B（Cと連携）: predict(image: PIL.Image.Image) -> PredictionResult。

いまは【ダミー】: 画像の中身は見ずに、決まった値を返すだけ。
形（入力と出力）だけ先に固定して、C・Aが組み込みを始められるようにする。
本物のモデルができたら、この関数の中身だけを差し替える。
差し替え後は、前処理・閾値・非負化・逆変換後の材料ID・存在スコア・g重量を返す。
総重量=出力材料重量合計+その他重量。料理名分類不可時はname/confidenceともnull。
栄養・価格計算・DBアクセスは実装しない。契約はdocs/contracts/ml.md参照。
"""
from PIL import Image

from food_ml.contracts import IngredientPrediction, PredictionResult

DUMMY_MODEL_VERSION = "0.0.0-dummy"  # ダミーだと一目でわかるバージョン名


def predict(image: Image.Image) -> PredictionResult:
    if not isinstance(image, Image.Image):
        raise TypeError("image には PIL.Image.Image を渡してください")

    ingredients: list[IngredientPrediction] = [
        {"ingredient_id": "food_001", "confidence": 0.95, "estimated_weight_g": 180.0},
        {"ingredient_id": "food_002", "confidence": 0.80, "estimated_weight_g": 60.0},
    ]
    unidentified_weight_g = 20.0
    total = sum(i["estimated_weight_g"] for i in ingredients) + unidentified_weight_g

    return {
        "model_version": DUMMY_MODEL_VERSION,
        "dish_name": None,
        "dish_confidence": None,
        "estimated_total_weight_g": total,
        "unidentified_weight_g": unidentified_weight_g,
        "ingredients": ingredients,
    }

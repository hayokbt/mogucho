"""担当B（Cと連携）: predict(image: PIL.Image.Image) -> PredictionResult。

使い方（サーバー側）:
    import food_ml
    food_ml.load_model("server-side/models/ingredient_model/v1.0.0")  # 起動時に1回だけ
    result = food_ml.predict(image)                                    # 画像ごとに呼ぶ
load_model を呼ばずに predict した場合は、環境変数 FOOD_ML_MODEL_DIR のフォルダから読み込む。

モデル一式（同じ版の3ファイル。学習データなし・GPUなしで復元できる）:
    model_weights.pth      … 学習済みの重み（PyTorch state_dict）
    model_config.json      … モデル構造・版・画像サイズ・正規化・材料別閾値・重量の単位
    ingredient_labels.json … 出力の番号 → 材料ID

predict の中でやること:
    前処理（縦長の写真は90度回して横長に → 288x384 → 正規化）
    → 推論（config の postprocess.tta が "flip4" なら、上下左右に反転した4枚の答えを平均）→ 存在スコア
    → 重さを g に戻す（×weight_scale_g）→ 材料別閾値で出力する材料を選ぶ
    → 出力する材料の重さを補正（postprocess.weight_blend があるとき）→ 出力を整える
総重量のルール（keep_all）:
    総重量 = モデルが答えた全材料の重さ + その他の重さ（補正前の重さで計算）
            config の weight_mode が conditional なら、全材料の (存在スコア × 重さ) + その他の重さ
    unidentified_weight_g = 総重量 - 出力する材料の重さ合計（補正後）。マイナスになるときは 0 にし、
                            総重量 = 出力する材料の重さ合計 とする
    estimated_total_weight_g = 出力する材料の重さ合計 + unidentified_weight_g
    v1.0.0 のように postprocess が無い config では、反転なし・補正なし（今までどおり）で動く。
料理名は推定しないので dish_name / dish_confidence は None。
栄養・価格計算・DBアクセスは実装しない。契約は docs/contracts/ml.md 参照。
"""
import json
import os
from pathlib import Path

import torch
from PIL import Image

from food_ml.contracts import IngredientPrediction, PredictionResult
from food_ml.models import build_model, expected_weights, predict_with_tta
from food_ml.preprocessing import build_transform

DUMMY_MODEL_VERSION = "0.0.0-dummy"  # ダミーだと一目でわかるバージョン名
MODEL_DIR_ENV = "FOOD_ML_MODEL_DIR"


class IngredientPredictor:
    """モデル一式のフォルダを読み込み、画像1枚から PredictionResult を作る。"""

    def __init__(self, model_dir: str | Path, device: str | None = None):
        model_dir = Path(model_dir)
        self.config = json.loads((model_dir / "model_config.json").read_text(encoding="utf-8"))
        labels = json.loads((model_dir / "ingredient_labels.json").read_text(encoding="utf-8"))
        rows = sorted(labels["ingredients"], key=lambda r: int(r["index"]))
        self.ingredient_ids = [r["ingredient_id"] for r in rows]

        n = self.config["num_ingredients"]
        if len(self.ingredient_ids) != n:
            raise ValueError(f"ラベル数 {len(self.ingredient_ids)} と出力数 {n} が一致しません")

        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        # ensemble_architectures があれば、いくつかのモデルの平均（アンサンブル）。v1.0.0 には無い
        self.model = build_model(n, self.config["architecture"], self.config.get("ensemble_architectures"))
        state = torch.load(model_dir / "model_weights.pth", map_location="cpu", weights_only=True)
        self.model.load_state_dict(state)
        self.model.to(self.device).eval()

        self.model_version = self.config["model_version"]
        self.weight_scale_g = float(self.config["weight_scale_g"])
        th = self.config["thresholds"]
        self.thresholds = torch.tensor([th[i] for i in self.ingredient_ids], dtype=torch.float32)
        self.transform = build_transform(train=False)

        post = self.config.get("postprocess") or {}  # v1.0.0 には無い
        self.tta = post.get("tta", "none")
        self.weight_mode = self.config.get("weight_mode", "marginal")  # v1.0.0 には無い
        blend = post.get("weight_blend")
        if blend and blend["alpha"] < 1.0:
            self.blend_alpha = float(blend["alpha"])
            self.blend_median_g = torch.tensor([blend["median_g"][i] for i in self.ingredient_ids],
                                               dtype=torch.float32)
            self.blend_total_mean_g = float(blend["total_mean_g"])
        else:
            self.blend_alpha = 1.0

    @torch.inference_mode()
    def predict_raw(self, image: Image.Image) -> dict:
        """predict の途中の値（評価用）。全材料ぶんの スコア・重さ(g, 補正後)・閾値を超えたか・総重量(keep_all)。"""
        if not isinstance(image, Image.Image):
            raise TypeError("image には PIL.Image.Image を渡してください")
        image = image.convert("RGB")
        if image.height > image.width:
            # 学習した写真は横長（横640x縦480）。縦長のまま縮めると形がゆがむので、横長に回す。
            image = image.transpose(Image.Transpose.ROTATE_90)

        x = self.transform(image).unsqueeze(0).to(self.device)
        scores, weights, other = predict_with_tta(self.model, x, self.tta)
        scores = scores[0].cpu()
        grams = weights[0].cpu() * self.weight_scale_g
        other_g = float(other[0, 0].cpu()) * self.weight_scale_g
        passed = scores >= self.thresholds
        total_keep_all = float(expected_weights(scores, grams, self.weight_mode).sum()) + other_g
        if self.blend_alpha < 1.0:
            # モデルの重さは軽めに出るので、「その材料の真ん中の重さ × 皿の大きさ」と混ぜる
            scaled_median = self.blend_median_g * (total_keep_all / self.blend_total_mean_g)
            grams = self.blend_alpha * grams + (1 - self.blend_alpha) * scaled_median
        return {"scores": scores, "grams": grams, "passed": passed, "total_keep_all": total_keep_all}

    def predict(self, image: Image.Image) -> PredictionResult:
        raw = self.predict_raw(image)
        scores, grams, passed, total_keep_all = raw["scores"], raw["grams"], raw["passed"], raw["total_keep_all"]

        ingredients: list[IngredientPrediction] = []
        for j in torch.argsort(scores, descending=True).tolist():  # スコアの高い順
            if passed[j]:
                ingredients.append({
                    "ingredient_id": self.ingredient_ids[j],
                    "confidence": round(float(scores[j]), 4),
                    "estimated_weight_g": round(float(grams[j]), 1),
                })
        output_sum = sum(i["estimated_weight_g"] for i in ingredients)
        unidentified = round(max(total_keep_all - output_sum, 0.0), 1)
        total = round(output_sum + unidentified, 1)

        return {
            "model_version": self.model_version,
            "dish_name": None,
            "dish_confidence": None,
            "estimated_total_weight_g": total,
            "unidentified_weight_g": unidentified,
            "ingredients": ingredients,
        }


_predictor: IngredientPredictor | None = None


def load_model(model_dir: str | Path, device: str | None = None) -> None:
    """モデル一式を読み込んで保持する。サーバー起動時に1回だけ呼ぶ。"""
    global _predictor
    _predictor = IngredientPredictor(model_dir, device)


def is_model_loaded() -> bool:
    return _predictor is not None


def get_model_version() -> str | None:
    return _predictor.model_version if _predictor else None


def predict(image: Image.Image) -> PredictionResult:
    """画像1枚 → 材料ID・存在スコア・推定重量(g)・総重量(g)。"""
    if _predictor is None:
        model_dir = os.environ.get(MODEL_DIR_ENV)
        if not model_dir:
            raise RuntimeError(f"モデルが読み込まれていません。load_model(フォルダ) を呼ぶか、"
                               f"環境変数 {MODEL_DIR_ENV} にモデル一式のフォルダを指定してください")
        load_model(model_dir)
    return _predictor.predict(image)


def predict_dummy(image: Image.Image) -> PredictionResult:
    """【ダミー】画像の中身は見ずに決まった値を返す（モデルがない環境での接続確認用）。"""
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

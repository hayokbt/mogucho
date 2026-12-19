"""料理の推論前に、独立した食べ物/非食べ物モデルで入力を確認する。"""
import hashlib
import json
import math
from pathlib import Path

from PIL import Image

from app.schemas.errors import ApiError

MODEL_REPOSITORY = "mrdbourke/food-not-food-classifier-csatv2-v2"
MODEL_REVISION = "a2b248a8a4de4bb788be17d5a54334f06a839e4f"
ARCHITECTURE = "csatv2.r512_in1k"
LABELS = ["food_or_drink", "not_food_or_drink"]
BUNDLE_FILES = {
    "config.json": (2270, "cf72b7e619253fc656c7dc430e94adef1d37e8574d8ffabd8812b412736fab38"),
    "model.safetensors": (42906240, "cb2ba0542d0d3518b7255942b4b120033911a480b09932da8b3a3b4d1d0a7fb4"),
}
NOT_FOOD_MESSAGE = "料理・食べ物の写真ではないと判定されました。料理がはっきり写るように撮り直してください。"
UNRECOGNIZED_FOOD_MESSAGE = "料理の材料を確認できなかったため記録できません。料理全体がはっきり写るように撮り直してください。"


def verify_bundle_file(path: Path) -> None:
    size, expected = BUNDLE_FILES[path.name]
    if path.stat().st_size != size:
        raise ValueError("料理判定モデルのファイルサイズが一致しません")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError("料理判定モデルの内容が固定版と一致しません")


class FoodDetector:
    def __init__(self, directory: Path):
        # 推論を有効にした起動時だけ任意依存を読み込む。ネットワーク取得は行わない。
        import timm
        from safetensors.torch import load_file
        import torch

        directory = Path(directory)
        for name in BUNDLE_FILES:
            verify_bundle_file(directory / name)
        config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
        if (config.get("timm_id") != ARCHITECTURE or config.get("labels") != LABELS
                or config.get("input_size") != 512 or config.get("version") != "v2"):
            raise ValueError("料理判定モデルの設定が一致しません")
        self._torch = torch
        self._model = timm.create_model(ARCHITECTURE, pretrained=False, num_classes=2)
        self._model.load_state_dict(load_file(str(directory / "model.safetensors"), device="cpu"))
        self._model.to("cpu").eval()
        data_config = timm.data.resolve_data_config(self._model.pretrained_cfg)
        if tuple(data_config["input_size"]) != (3, 512, 512):
            raise ValueError("料理判定モデルの前処理サイズが一致しません")
        self._transform = timm.data.create_transform(**data_config, is_training=False)

    def food_probability(self, image: Image.Image) -> float:
        with self._torch.inference_mode():
            logits = self._model(self._transform(image.convert("RGB")).unsqueeze(0)).float()
            if tuple(logits.shape) != (1, 2) or not self._torch.isfinite(logits).all().item():
                raise ValueError("料理判定モデルの出力が不正です")
            probability = float(logits.softmax(dim=1)[0, 0].item())
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("料理判定の確率が不正です")
        return probability

    def require_food(self, image: Image.Image) -> None:
        # 公開モデルの2クラスのうち、食べ物側が高い場合だけ解析を許可する。
        # 同率も非承認とし、障害時や不明な出力を食べ物として通さない。
        if self.food_probability(image) <= 0.5:
            raise ApiError("NOT_FOOD_IMAGE", NOT_FOOD_MESSAGE)

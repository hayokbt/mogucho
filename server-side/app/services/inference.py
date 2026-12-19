"""アプリ単位の任意CPUモデル。ML依存は設定された起動時だけ読み込む。"""
import importlib
import json
import logging
from pathlib import Path
from threading import Lock

from PIL import Image

from app.database.repositories import MasterRepository
from app.config import DEFAULT_FOOD_MODEL_DIR
from app.materials.catalog import read_catalog, validate_ml_labels
from app.schemas.errors import ApiError
from app.services.materials import ModelPrediction
from app.services.food_detection import FoodDetector, UNRECOGNIZED_FOOD_MESSAGE

logger = logging.getLogger(__name__)


class InferenceService:
    def __init__(self):
        self._predictor = None
        self._food_detector = None
        self._lock = Lock()
        self.model_version: str | None = None
        self.ingredient_ids: tuple[str, ...] = ()

    def load(self, directory: Path | None, food_directory: Path = DEFAULT_FOOD_MODEL_DIR) -> None:
        self.close()
        if directory is None:
            return
        try:
            config = json.loads((directory / "model_config.json").read_text(encoding="utf-8"))
            labels_path = directory / "ingredient_labels.json"
            labels = json.loads(labels_path.read_text(encoding="utf-8"))
            catalog = read_catalog()
            validate_ml_labels(catalog, labels_path)
            if (config["label_version"] != "v1" or labels["label_version"] != "v1"
                    or type(config["num_ingredients"]) is not int or config["num_ingredients"] != 55):
                raise ValueError("ラベル版・出力数が不一致です")
            version = config["model_version"]
            if not isinstance(version, str) or not version.strip() or version != version.strip():
                raise ValueError("モデル版が不正です")
            if not (directory / "model_weights.pth").is_file():
                raise ValueError("モデル重みがありません")
            # food_mlはMLのCPU推論用依存とともに明示的に導入する。sys.pathは変更しない。
            preprocessing = importlib.import_module("food_ml.preprocessing")
            expected_input = {
                "color": "RGB", "size_hw": list(preprocessing.IMAGE_SIZE),
                "normalize_mean": preprocessing.IMAGENET_MEAN,
                "normalize_std": preprocessing.IMAGENET_STD,
            }
            if any(config["input"].get(key) != value for key, value in expected_input.items()):
                raise ValueError("前処理設定とML実装が不一致です")
            if config["weight_scale_g"] != preprocessing.WEIGHT_SCALE_G:
                raise ValueError("重量単位が不一致です")
            module = importlib.import_module("food_ml.inference")
            food_detector = FoodDetector(food_directory)
            predictor = module.IngredientPredictor(directory, device="cpu")
            ids = tuple(item.ingredient_id for item in sorted(catalog.ingredients, key=lambda item: item.index))
            if predictor.model_version != version or tuple(predictor.ingredient_ids) != ids:
                raise ValueError("読込モデルの版・ラベルが不一致です")
            self._predictor = predictor
            self._food_detector = food_detector
            self.ingredient_ids = ids
            self.model_version = version
        except Exception:
            # 設定不整合・依存未導入・重み破損でもAPI起動は続ける。入力やパスをログへ出さない。
            self.close()
            logger.warning("CPUモデルを準備できませんでした。材料モデル・料理判定モデルの設定・依存・配置を確認してください。")

    def close(self) -> None:
        self._predictor = None
        self._food_detector = None
        self.ingredient_ids = ()
        self.model_version = None

    def require_ready(self) -> None:
        if self._predictor is None or self._food_detector is None:
            raise ApiError("MODEL_NOT_READY", "解析モデルの準備ができていません。")

    def validate_master(self, repository: MasterRepository) -> None:
        rows = repository.connection.execute(
            "SELECT ingredient_id, is_active FROM ingredients WHERE is_model_supported=1").fetchall()
        if ({row["ingredient_id"] for row in rows} != set(self.ingredient_ids)
                or any(not row["is_active"] for row in rows)):
            raise ApiError("DATABASE_NOT_READY", "モデル材料マスターの準備ができていません。")

    def predict(self, image: Image.Image) -> ModelPrediction:
        self.require_ready()
        # MLの共有状態に同時に入らない。GPU/自動ロード/ダミーの経路は使わない。
        with self._lock:
            self._food_detector.require_food(image)
            result = ModelPrediction.model_validate(self._predictor.predict(image))
        if (result.model_version != self.model_version
                or any(item.ingredient_id not in self.ingredient_ids for item in result.ingredients)):
            raise ValueError("推論結果の版・材料IDが不一致です")
        if not any(item.estimated_weight_g > 0 for item in result.ingredients):
            raise ApiError("FOOD_NOT_RECOGNIZED", UNRECOGNIZED_FOOD_MESSAGE)
        return result

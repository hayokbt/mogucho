from pathlib import Path
from types import SimpleNamespace

from PIL import Image
import pytest

from app.schemas.errors import ApiError
from app.services.food_detection import FoodDetector, NOT_FOOD_MESSAGE, verify_bundle_file
from app.services.inference import InferenceService


@pytest.mark.parametrize("probability", [0.0, 0.49, 0.5])
def test_non_food_or_tie_is_rejected(probability, monkeypatch):
    detector = object.__new__(FoodDetector)
    monkeypatch.setattr(detector, "food_probability", lambda image: probability)
    with Image.new("RGB", (16, 16)) as image, pytest.raises(ApiError) as error:
        detector.require_food(image)
    assert error.value.code == "NOT_FOOD_IMAGE"
    assert error.value.message == NOT_FOOD_MESSAGE


@pytest.mark.parametrize("probability", [0.50001, 0.9, 1.0])
def test_food_class_win_can_proceed(probability, monkeypatch):
    detector = object.__new__(FoodDetector)
    monkeypatch.setattr(detector, "food_probability", lambda image: probability)
    with Image.new("RGB", (16, 16)) as image:
        detector.require_food(image)


@pytest.mark.parametrize("logits", [[[float("nan"), 1.]], [[1., float("inf")]], [[1., 2., 3.]], [[1.], [2.]]])
def test_invalid_detector_output_is_not_mislabeled_as_non_food(logits):
    torch = pytest.importorskip("torch")
    detector = object.__new__(FoodDetector)
    detector._torch = torch
    detector._model = lambda image: torch.tensor(logits)
    detector._transform = lambda image: torch.zeros(3, 16, 16)
    with Image.new("RGB", (16, 16)) as image, pytest.raises(ValueError):
        detector.food_probability(image)


def test_detector_failure_does_not_load_ingredient_model(model_bundle, monkeypatch):
    directory, _, _, calls, _ = model_bundle
    def missing(directory):
        raise FileNotFoundError("not downloaded")
    monkeypatch.setattr("app.services.inference.FoodDetector", missing)
    service = InferenceService()
    service.load(directory)
    assert service.model_version is None
    assert calls == []
    with pytest.raises(ApiError) as error:
        service.require_ready()
    assert error.value.code == "MODEL_NOT_READY"


def test_non_food_never_reaches_ingredient_inference(model_bundle, monkeypatch):
    directory, _, _, calls, _ = model_bundle
    class RejectedFood:
        def __init__(self, directory): pass
        def require_food(self, image):
            raise ApiError("NOT_FOOD_IMAGE", NOT_FOOD_MESSAGE)
    monkeypatch.setattr("app.services.inference.FoodDetector", RejectedFood)
    service = InferenceService()
    service.load(directory)
    with Image.new("RGB", (16, 16)) as image, pytest.raises(ApiError) as error:
        service.predict(image)
    assert error.value.code == "NOT_FOOD_IMAGE"
    assert calls == [("load", directory, "cpu")]


@pytest.mark.parametrize("ingredients", [[], [dict(ingredient_id="white_rice", confidence=.99, estimated_weight_g=0.)]])
def test_empty_or_zero_weight_ingredients_cannot_be_saved(model_bundle, ingredients):
    directory, _, _, _, prediction = model_bundle
    prediction.update(ingredients=ingredients, estimated_total_weight_g=50., unidentified_weight_g=50.)
    service = InferenceService()
    service.load(directory)
    with Image.new("RGB", (16, 16)) as image, pytest.raises(ApiError) as error:
        service.predict(image)
    assert error.value.code == "FOOD_NOT_RECOGNIZED"


def test_corrupt_bundle_is_not_accepted(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{}")
    with pytest.raises(ValueError):
        verify_bundle_file(path)

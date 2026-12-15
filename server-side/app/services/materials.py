"""材料計算の入力・結果。MLは調理後可食部g、料理はseedが明示する材料状態の可食部g。"""
from dataclasses import dataclass
import math
from typing import Self

from pydantic import model_validator

from app.schemas.common import (
    CalculationStatus, Confidence, ContractModel, Grams, NonEmptyString, Nutrition,
)


class IngredientPortion(ContractModel):
    ingredient_id: NonEmptyString
    estimated_weight_g: Grams


class PredictedIngredient(IngredientPortion):
    confidence: Confidence


class ModelPrediction(ContractModel):
    """food_ml.PredictionResultの6項目。ML依存や重量換算をサーバーへ持ち込まない。"""
    model_version: NonEmptyString
    dish_name: NonEmptyString | None
    dish_confidence: Confidence | None
    estimated_total_weight_g: Grams
    unidentified_weight_g: Grams
    ingredients: list[PredictedIngredient]

    @model_validator(mode="after")
    def consistent_prediction(self) -> Self:
        validate_portions(self.ingredients, self.unidentified_weight_g)
        if (self.dish_name is None) != (self.dish_confidence is None):
            raise ValueError("料理名とスコアは両方nullまたは両方指定してください")
        try:
            total = math.fsum([i.estimated_weight_g for i in self.ingredients] + [self.unidentified_weight_g])
        except OverflowError as error:
            raise ValueError("材料重量合計が有限値の範囲を超えています") from error
        if not math.isclose(self.estimated_total_weight_g, total, rel_tol=0, abs_tol=0.1):
            raise ValueError("MLの総重量と材料重量+その他重量が一致しません")
        return self


def validate_portions(portions: list[IngredientPortion], unidentified_weight_g: float) -> None:
    if isinstance(unidentified_weight_g, bool) or not math.isfinite(unidentified_weight_g) or unidentified_weight_g < 0:
        raise ValueError("その他重量は有限の非負gで指定してください")
    ids = [row.ingredient_id for row in portions]
    if len(ids) != len(set(ids)):
        raise ValueError("材料IDが重複しています")


@dataclass(frozen=True)
class NutritionCalculation:
    nutrition: Nutrition
    status: CalculationStatus
    partial_nutrients: list[str]
    warnings: list[str]


@dataclass(frozen=True)
class PriceCalculation:
    estimated_price_yen: int | None
    status: CalculationStatus
    ingredient_prices: dict[str, int | None]
    warnings: list[str]


def unique_warnings(warnings: list[str]) -> list[str]:
    return list(dict.fromkeys(warnings))

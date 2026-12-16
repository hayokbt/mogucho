"""画像解析応答の契約。画像受信・推論・計算処理はC08で実装する。"""
import math
from typing import Self

from pydantic import Field, model_validator

from app.schemas.common import (
    CalculationStatus, Confidence, ContractModel, Grams, NonEmptyString, Nutrition,
)


class AnalyzedIngredient(ContractModel):
    ingredient_id: NonEmptyString
    name: NonEmptyString
    estimated_weight_g: Grams
    confidence: Confidence


class MealAnalysisResponse(ContractModel):
    analysis_id: NonEmptyString
    model_version: NonEmptyString
    dish_name: NonEmptyString | None
    dish_confidence: Confidence | None
    estimated_total_weight_g: Grams
    unidentified_weight_g: Grams
    ingredients: list[AnalyzedIngredient]
    nutrition: Nutrition
    nutrition_status: CalculationStatus
    warnings: list[NonEmptyString] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent_result(self) -> Self:
        if (self.dish_name is None) != (self.dish_confidence is None):
            raise ValueError("料理名とスコアは両方null、または両方指定してください")
        ids = [item.ingredient_id for item in self.ingredients]
        if len(ids) != len(set(ids)):
            raise ValueError("材料IDが重複しています")
        total = sum(item.estimated_weight_g for item in self.ingredients) + self.unidentified_weight_g
        if not math.isclose(self.estimated_total_weight_g, total, rel_tol=0, abs_tol=0.1):
            raise ValueError("総重量は材料重量合計とその他重量の和に一致させてください")
        known = any(value is not None for value in self.nutrition.model_dump().values())
        if (self.nutrition_status == "unavailable") == known:
            raise ValueError("栄養値の有無とnutrition_statusが一致しません")
        if self.nutrition_status == "estimated" and (
                any(value is None for value in self.nutrition.model_dump().values()) or self.unidentified_weight_g > 0):
            raise ValueError("欠損栄養またはその他重量がある結果はpartialにしてください")
        return self

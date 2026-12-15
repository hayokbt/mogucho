"""1人前の料理要約と料理詳細の契約。"""
from typing import Literal

from pydantic import AnyHttpUrl, Field

from app.schemas.common import ContractModel, Grams, NonEmptyString, Nutrition, Yen


class RecipeSummary(ContractModel):
    recipe_id: NonEmptyString
    name: NonEmptyString
    serving_weight_g: Grams
    price_yen: Yen


class RecipeIngredientResponse(ContractModel):
    ingredient_id: NonEmptyString
    name: NonEmptyString
    weight_g: Grams
    weight_basis: Literal["prepared", "raw_input"]


class RecipeDetailResponse(RecipeSummary):
    nutrition: Nutrition
    recipe_url: AnyHttpUrl
    ingredients: list[RecipeIngredientResponse] = Field(default_factory=list)
    calculation_note: NonEmptyString | None = None

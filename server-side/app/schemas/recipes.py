"""1人前の料理要約と料理詳細の契約。"""
from pydantic import AnyHttpUrl

from app.schemas.common import ContractModel, Grams, NonEmptyString, Nutrition, Yen


class RecipeSummary(ContractModel):
    recipe_id: NonEmptyString
    name: NonEmptyString
    serving_weight_g: Grams
    price_yen: Yen


class RecipeDetailResponse(RecipeSummary):
    nutrition: Nutrition
    recipe_url: AnyHttpUrl

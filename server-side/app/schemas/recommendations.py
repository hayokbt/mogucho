"""推薦APIの入出力。欠損値と既知の部分集計を区別する。"""
from typing import Annotated, Self

from pydantic import Field, model_validator

from app.schemas.common import ContractModel, NutrientName, Nutrition, Yen
from app.schemas.recipes import RecipeSummary


class RecommendationRequest(ContractModel):
    budget_yen: Yen
    max_dishes: Annotated[int, Field(ge=1, le=3)] = 3
    limit: Annotated[int, Field(ge=1, le=3)] = 3
    current_nutrition: Nutrition = Field(default_factory=Nutrition)
    target_nutrition: Nutrition = Field(default_factory=Nutrition)
    nutrition_limits: Nutrition = Field(default_factory=Nutrition)
    partial_nutrients: list[NutrientName] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_partial_nutrients(self) -> Self:
        if len(self.partial_nutrients) != len(set(self.partial_nutrients)):
            raise ValueError("partial_nutrientsが重複しています")
        return self


class RecommendationCandidate(ContractModel):
    rank: Annotated[int, Field(ge=1, le=3)]
    score: float
    total_price_yen: Yen
    remaining_budget_yen: Yen
    recipes: Annotated[list[RecipeSummary], Field(min_length=1, max_length=3)]
    total_nutrition: Nutrition

    @model_validator(mode="after")
    def consistent_recipes(self) -> Self:
        ids = [recipe.recipe_id for recipe in self.recipes]
        if len(ids) != len(set(ids)):
            raise ValueError("同じ料理を重複して推薦できません")
        if self.total_price_yen != sum(recipe.price_yen for recipe in self.recipes):
            raise ValueError("合計価格と料理価格の合計が一致しません")
        return self


class RecommendationResponse(ContractModel):
    recommendations: Annotated[list[RecommendationCandidate], Field(max_length=3)]

    @model_validator(mode="after")
    def ordered_ranks(self) -> Self:
        if [item.rank for item in self.recommendations] != list(range(1, len(self.recommendations) + 1)):
            raise ValueError("候補はrankの1から連番で返してください")
        return self

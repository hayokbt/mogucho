"""計算用の標準分量。調理手順・画像は保存せず外部URLを案内する。"""
from datetime import date
import hashlib
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import AnyHttpUrl, Field, model_validator

from app.config import SERVER_ROOT
from app.schemas.common import ContractModel, NonEmptyString

DEFAULT_CATALOG = SERVER_ROOT / "seed/recipes/catalog.json"
RecipeId = Annotated[NonEmptyString, Field(max_length=128)]
PositiveGrams = Annotated[float, Field(gt=0)]


class RecipeMaterial(ContractModel):
    ingredient_id: NonEmptyString
    name: NonEmptyString
    expected_material_name: NonEmptyString
    food_code: Annotated[str, Field(pattern=r"^\d{5}$")]
    expected_food_name: NonEmptyString
    mapping_type: Literal["direct", "approximate"]
    notes: NonEmptyString


class RecipePortion(ContractModel):
    ingredient_id: NonEmptyString
    weight_g: PositiveGrams
    weight_basis: Literal["prepared", "raw_input"]


class RecipeDefinition(ContractModel):
    recipe_id: RecipeId
    name: NonEmptyString
    serving_weight_g: PositiveGrams
    serving_weight_note: NonEmptyString
    recipe_url: AnyHttpUrl
    source_note: NonEmptyString
    ingredients: list[RecipePortion] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_ingredients(self) -> Self:
        if len({i.ingredient_id for i in self.ingredients}) != len(self.ingredients):
            raise ValueError("同じ料理内で材料IDが重複しています")
        return self


class RecipeCatalog(ContractModel):
    version: NonEmptyString
    checked_on: date
    notes: NonEmptyString
    materials: list[RecipeMaterial] = Field(min_length=1)
    recipes: list[RecipeDefinition] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_and_defined(self) -> Self:
        ids = {m.ingredient_id for m in self.materials}
        if len(ids) != len(self.materials):
            raise ValueError("料理材料の定義が重複しています")
        if len({r.recipe_id for r in self.recipes}) != len(self.recipes):
            raise ValueError("料理IDが重複しています")
        for recipe in self.recipes:
            if {i.ingredient_id for i in recipe.ingredients} - ids:
                raise ValueError(f"{recipe.recipe_id}: 定義されていない材料があります")
        return self

    def digest(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


def read_recipe_catalog(path: Path = DEFAULT_CATALOG) -> RecipeCatalog:
    return RecipeCatalog.model_validate_json(path.read_text(encoding="utf-8"))

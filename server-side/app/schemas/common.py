"""APIで共有する単位・値域・19栄養項目。"""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Yen = Annotated[int, Field(ge=0, le=2_147_483_647)]  # Androidの保存用Intと揃える。
NonNegativeNumber = Annotated[float, Field(ge=0)]
Grams = NonNegativeNumber
Confidence = Annotated[float, Field(ge=0, le=1)]
CalculationStatus = Literal["estimated", "partial", "unavailable"]
NutrientName = Literal[
    "energy_kcal", "protein_g", "fat_g", "carbohydrate_g", "fiber_g",
    "salt_equivalent_g", "calcium_mg", "iron_mg", "potassium_mg", "magnesium_mg",
    "zinc_mg", "vitamin_a_ug", "vitamin_b1_mg", "vitamin_b2_mg", "vitamin_b6_mg",
    "vitamin_b12_ug", "vitamin_c_mg", "vitamin_d_ug", "vitamin_e_mg",
]


class Nutrition(ContractModel):
    """100g当たり/1食/1人前の区別は使用箇所で決まる。nullは欠損、0は既知の0。"""
    energy_kcal: NonNegativeNumber | None = None
    protein_g: NonNegativeNumber | None = None
    fat_g: NonNegativeNumber | None = None
    carbohydrate_g: NonNegativeNumber | None = None
    fiber_g: NonNegativeNumber | None = None
    salt_equivalent_g: NonNegativeNumber | None = None
    calcium_mg: NonNegativeNumber | None = None
    iron_mg: NonNegativeNumber | None = None
    potassium_mg: NonNegativeNumber | None = None
    magnesium_mg: NonNegativeNumber | None = None
    zinc_mg: NonNegativeNumber | None = None
    vitamin_a_ug: NonNegativeNumber | None = None
    vitamin_b1_mg: NonNegativeNumber | None = None
    vitamin_b2_mg: NonNegativeNumber | None = None
    vitamin_b6_mg: NonNegativeNumber | None = None
    vitamin_b12_ug: NonNegativeNumber | None = None
    vitamin_c_mg: NonNegativeNumber | None = None
    vitamin_d_ug: NonNegativeNumber | None = None
    vitamin_e_mg: NonNegativeNumber | None = None

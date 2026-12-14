"""調理状態付き成分表の100g値を、材料の可食部重量へ比例配分する。"""
import json
import math

from app.database.repositories import MasterRepository
from app.schemas.common import Nutrition
from app.services.materials import IngredientPortion, NutritionCalculation, unique_warnings, validate_portions


def calculate_nutrition(repository: MasterRepository, portions: list[IngredientPortion], *,
                        unidentified_weight_g: float = 0.0) -> NutritionCalculation:
    validate_portions(portions, unidentified_weight_g)
    fields = tuple(Nutrition.model_fields)
    contributions = {field: [] for field in fields}
    incomplete = set(fields) if unidentified_weight_g > 0 else set()
    warnings = []
    if unidentified_weight_g > 0:
        warnings.append(f"UNIDENTIFIED_WEIGHT: その他{unidentified_weight_g:g}gの栄養は計算対象外")
    for portion in portions:
        identifier, weight = portion.ingredient_id, portion.estimated_weight_g
        if weight == 0:
            continue
        ingredient = repository.get_ingredient(identifier)
        food = repository.get_food_for_ingredient(identifier)
        values = repository.get_food_nutrition(food["food_code"]) if food else None
        if not ingredient or not ingredient["is_active"] or not food or not values:
            incomplete.update(fields)
            warnings.append(f"NUTRITION_UNMAPPED:{identifier}: 有効な材料・食品対応・栄養値がありません")
            continue
        if food["mapping_type"] == "approximate":
            warnings.append(f"APPROXIMATE_FOOD:{identifier}: {food['mapping_notes'] or food['food_name']}")
        warnings.append(f"FOOD_STATE:{identifier}: {food['food_code']} {food['cooking_state'] or '状態未記載'}")
        try:
            flags = json.loads(values["value_flags_json"] or "{}")
            if not isinstance(flags, dict):
                flags = {}
        except (ValueError, TypeError):
            flags = {}
            warnings.append(f"NUTRIENT_FLAGS_INVALID:{identifier}: 原資料フラグを読めません")
        missing, trace, estimated = [], [], []
        for field in fields:
            value = values[field]
            contribution = None
            if value is not None and math.isfinite(value) and value >= 0:
                contribution = value * (weight / 100)
            if contribution is None or not math.isfinite(contribution):
                incomplete.add(field)
                missing.append(field)
                continue
            contributions[field].append(contribution)
            flag = flags.get(field, {})
            if isinstance(flag, dict):
                if flag.get("trace"):
                    trace.append(field)
                if flag.get("estimated"):
                    estimated.append(field)
                if flag.get("annotation"):
                    warnings.append(f"NUTRIENT_ANNOTATION:{identifier}: {field} {flag['annotation']}（食品の備考参照）")
        for code, names in (("NUTRIENT_MISSING", missing), ("NUTRIENT_TRACE_AS_ZERO", trace),
                            ("NUTRIENT_ESTIMATED", estimated)):
            if names:
                warnings.append(f"{code}:{identifier}: {','.join(names)}")
    totals = {}
    for field, numbers in contributions.items():
        try:
            totals[field] = math.fsum(numbers) if numbers else None
        except OverflowError:
            totals[field] = None
            incomplete.add(field)
            warnings.append(f"NUTRIENT_OUT_OF_RANGE: {field}")
    known = any(value is not None for value in totals.values())
    status = "unavailable" if not known else "partial" if incomplete else "estimated"
    return NutritionCalculation(Nutrition(**totals), status, sorted(incomplete), unique_warnings(warnings))

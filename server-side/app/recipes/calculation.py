"""料理キャッシュを栄養だけから生成する。欠損寄与を公開値で0にしない。"""
from datetime import datetime, timezone
import json

from app.materials.foods import upsert_rows
from app.recipes.snapshot import SOURCE_KIND, input_signature
from app.services.materials import IngredientPortion
from app.services.nutrition import calculate_nutrition


def write_recipe_nutrition(repository, recipe_id: str, components: list[dict], context: dict) -> dict:
    portions = [IngredientPortion(ingredient_id=i["ingredient_id"], estimated_weight_g=i["weight_g"])
                for i in components]
    calculation = calculate_nutrition(repository, portions)
    known = calculation.nutrition.model_dump()
    public = {field: None if field in calculation.partial_nutrients else value for field, value in known.items()}
    warnings = list(calculation.warnings)
    if any(i["weight_basis"] == "raw_input" for i in components):
        warnings.append("RAW_INPUT_NUTRITION: 投入時の成分を合算。調理による成分損失は未補正")
    source = {**context, "type": SOURCE_KIND, "calculated_at": int(datetime.now(timezone.utc).timestamp()*1000),
              "nutrition_status": calculation.status, "partial_nutrients": calculation.partial_nutrients,
              "known_totals": known, "warnings": warnings, "components": components,
              "input_signature": input_signature(repository, components)}
    upsert_rows(repository.connection, "recipe_nutrition", [{"recipe_id": recipe_id, **public,
                 "nutrition_source": json.dumps(source, ensure_ascii=False)}])
    return {"recipe_id": recipe_id, "nutrition_status": calculation.status,
            "partial_nutrients": calculation.partial_nutrients, "warnings": warnings,
            "is_active": any(value is not None for value in public.values())}

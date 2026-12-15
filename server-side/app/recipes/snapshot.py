"""計算時の材料・食品対応・成分・単価を識別し、古い計算結果を返さない。"""
import hashlib
import json

from app.database.repositories import MasterRepository

SOURCE_KIND = "mogucho-recipe-v1"


def input_signature(repository: MasterRepository, portions: list[dict]) -> str:
    inputs = []
    for portion in sorted(portions, key=lambda row: row["ingredient_id"]):
        identifier = portion["ingredient_id"]
        food = repository.get_food_for_ingredient(identifier)
        inputs.append({"ingredient_id": identifier, "weight_g": float(portion["weight_g"]),
                       "ingredient": repository.get_ingredient(identifier), "food": food,
                       "nutrition": repository.get_food_nutrition(food["food_code"]) if food else None,
                       "price": repository.get_ingredient_price(identifier)})
    raw = json.dumps(inputs, ensure_ascii=False, sort_keys=True, allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()

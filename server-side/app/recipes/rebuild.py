"""C05で料理全体を計算し、完全な価格を持つものだけを有効化する。"""
from datetime import date, datetime, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from app.database.connection import database_connection, transaction, validate_database
from app.database.repositories import MasterRepository
from app.materials.foods import upsert_rows
from app.recipes.catalog import DEFAULT_CATALOG, RecipeCatalog, read_recipe_catalog
from app.recipes.snapshot import SOURCE_KIND, input_signature
from app.services.materials import IngredientPortion, unique_warnings
from app.services.nutrition import calculate_nutrition
from app.services.pricing import calculate_pricing


def _install_mappings(connection, catalog: RecipeCatalog, now: int) -> None:
    """C04の内部材料に、別途確認した栄養用食品を対応付ける。MLの対応は変えない。"""
    for material in catalog.materials:
        row = connection.execute("SELECT * FROM ingredients WHERE ingredient_id=?", (material.ingredient_id,)).fetchone()
        if row is None or row["source_dataset"] != "server-pricing" or row["is_model_supported"]:
            raise ValueError(f"{material.ingredient_id}: 先に購入/加工材料を取り込んでください")
        if row["name_ja"] != material.expected_material_name:
            raise ValueError(f"{material.ingredient_id}: 材料の種類/状態が料理定義と一致しません")
        food = connection.execute("SELECT food_name FROM foods WHERE food_code=?", (material.food_code,)).fetchone()
        if food is None or food[0] != material.expected_food_name:
            raise ValueError(f"{material.ingredient_id}: 栄養用食品の番号/名称が一致しません")
        old = connection.execute("SELECT * FROM ingredient_food_mappings WHERE ingredient_id=?",
                                 (material.ingredient_id,)).fetchone()
        if old and (old["food_code"], old["mapping_type"], old["notes"]) == (
                material.food_code, material.mapping_type, material.notes):
            continue
        connection.execute("""UPDATE recipes SET is_active=0 WHERE recipe_id IN
            (SELECT recipe_id FROM recipe_ingredients WHERE ingredient_id=?)""", (material.ingredient_id,))
        upsert_rows(connection, "ingredient_food_mappings", [{"ingredient_id": material.ingredient_id,
            "food_code": material.food_code, "mapping_type": material.mapping_type,
            "notes": material.notes, "updated_at": now}])


def _owned_recipes(connection) -> set[str]:
    row = connection.execute("SELECT remarks FROM dataset_metadata WHERE dataset_id='recipe-catalog'").fetchone()
    if row is None:
        return set()
    try:
        ids = json.loads(row[0])["owned_recipe_ids"]
        if not isinstance(ids, list) or not all(isinstance(identifier, str) for identifier in ids):
            raise ValueError
        return set(ids)
    except (ValueError, KeyError, TypeError) as error:
        raise ValueError("料理マスターの所有記録が不正です") from error


def rebuild_recipes(connection, catalog: RecipeCatalog, *, as_of: date | None = None,
                    require_complete: bool = False,
                    catalog_source: str = "repository:server-side/seed/recipes/catalog.json") -> dict:
    """呼出側のトランザクションで動く。価格未計算の新規料理に0円を挿入しない。"""
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    as_of = as_of or datetime.now(ZoneInfo("Asia/Tokyo")).date()
    previous = _owned_recipes(connection)
    current = {r.recipe_id for r in catalog.recipes}
    existing = {r[0] for r in connection.execute("SELECT recipe_id FROM recipes")}
    collisions = (current & existing) - previous
    if collisions:
        raise ValueError(f"独自料理IDと衝突しています: {', '.join(sorted(collisions))}")
    _install_mappings(connection, catalog, now)
    connection.executemany("UPDATE recipes SET is_active=0,updated_at=? WHERE recipe_id=?",
                           [(now, identifier) for identifier in previous-current])
    repo = MasterRepository(connection)
    materials = {m.ingredient_id: m for m in catalog.materials}
    report = []
    for recipe in catalog.recipes:
        portions = [IngredientPortion(ingredient_id=i.ingredient_id, estimated_weight_g=i.weight_g)
                    for i in recipe.ingredients]
        nutrition = calculate_nutrition(repo, portions)
        price = calculate_pricing(repo, portions, as_of=as_of)
        warnings = unique_warnings(nutrition.warnings + price.warnings)
        if any(i.weight_basis == "raw_input" for i in recipe.ingredients):
            warnings.append("RAW_INPUT_NUTRITION: 投入時の成分を合算。調理による成分損失は未補正")
        entry = {"recipe_id": recipe.recipe_id, "price_status": price.status,
                 "price_yen": price.estimated_price_yen, "nutrition_status": nutrition.status,
                 "partial_nutrients": nutrition.partial_nutrients, "warnings": warnings,
                 "is_active": price.status == "estimated"}
        report.append(entry)
        if price.status != "estimated":
            connection.execute("UPDATE recipes SET is_active=0,updated_at=? WHERE recipe_id=?", (now, recipe.recipe_id))
            continue
        old = repo.get_recipe(recipe.recipe_id)
        dates = [repo.get_ingredient_price(i.ingredient_id)["price_checked_at"] for i in recipe.ingredients]
        upsert_rows(connection, "recipes", [{"recipe_id": recipe.recipe_id, "name": recipe.name,
            "serving_weight_g": recipe.serving_weight_g, "price_yen": price.estimated_price_yen,
            "recipe_url": str(recipe.recipe_url), "price_checked_at": min(dates), "is_active": 1,
            "created_at": old["created_at"] if old else now, "updated_at": now}])
        connection.execute("DELETE FROM recipe_ingredients WHERE recipe_id=?", (recipe.recipe_id,))
        component_rows = [{"ingredient_id": i.ingredient_id, "weight_g": i.weight_g} for i in recipe.ingredients]
        connection.executemany("INSERT INTO recipe_ingredients VALUES(?,?,?)",
                               [(recipe.recipe_id, i["ingredient_id"], i["weight_g"]) for i in component_rows])
        # 詳細APIに部分集計を完全値として渡さない。欠損寄与のある項目はnullにする。
        known = nutrition.nutrition.model_dump()
        public_values = {field: None if field in nutrition.partial_nutrients else value for field, value in known.items()}
        source = {"type": SOURCE_KIND, "catalog_version": catalog.version, "catalog_sha256": catalog.digest(),
                  "catalog_source": catalog_source, "as_of": as_of.isoformat(), "calculated_at": now,
                  "checked_on": catalog.checked_on.isoformat(), "recipe_url": str(recipe.recipe_url),
                  "source_note": recipe.source_note, "serving_weight_note": recipe.serving_weight_note,
                  "nutrition_status": nutrition.status, "partial_nutrients": nutrition.partial_nutrients,
                  "known_totals": known, "warnings": warnings, "input_signature": input_signature(repo, component_rows),
                  "components": [{**i.model_dump(), "name": materials[i.ingredient_id].name,
                                  "food_code": materials[i.ingredient_id].food_code} for i in recipe.ingredients]}
        upsert_rows(connection, "recipe_nutrition", [{"recipe_id": recipe.recipe_id, **public_values,
                                                    "nutrition_source": json.dumps(source, ensure_ascii=False)}])
    if require_complete and any(not item["is_active"] for item in report):
        raise ValueError("価格を完全に計算できない料理があるため、更新を取り消します")
    metadata = {"owned_recipe_ids": sorted(previous | current), "catalog_sha256": catalog.digest(),
                "quantity_basis": "各材料の宣言状態の可食部g。仕上がり重量とは別", "results": report}
    connection.execute("""INSERT INTO dataset_metadata VALUES(?,?,?,?,?,?,?)
        ON CONFLICT(dataset_id) DO UPDATE SET version=excluded.version, imported_at=excluded.imported_at,
        source_url=excluded.source_url, remarks=excluded.remarks""",
        ("recipe-catalog", "1人前の標準料理マスター", catalog.version,
         catalog_source, "標準分量は本プロジェクトで作成。外部本文・画像は保存しない",
         now, json.dumps(metadata, ensure_ascii=False)))
    return {"recipes": len(report), "active": sum(i["is_active"] for i in report),
            "deferred": sum(not i["is_active"] for i in report), "results": report}


def rebuild_recipe_database(database: Path, *, catalog_path: Path = DEFAULT_CATALOG,
                            as_of: date | None = None, require_complete: bool = False) -> dict:
    catalog = read_recipe_catalog(catalog_path)
    with database_connection(database, read_only=False) as connection:
        validate_database(connection)
        with transaction(connection):
            source = ("repository:server-side/seed/recipes/catalog.json" if catalog_path.resolve() == DEFAULT_CATALOG.resolve()
                      else catalog_path.resolve().as_uri())
            return rebuild_recipes(connection, catalog, as_of=as_of, require_complete=require_complete,
                                   catalog_source=source)

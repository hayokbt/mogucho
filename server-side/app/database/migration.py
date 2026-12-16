"""既存v1を明示的にv2へ移行する。DDLと栄養再計算を同じトランザクションで戻せる。"""
from datetime import datetime, timezone
import json
from pathlib import Path

from app.database.connection import (
    APPLICATION_ID, TABLES, _expected_columns, database_connection, transaction, validate_database,
)
from app.database.repositories import MasterRepository
from app.recipes.calculation import write_recipe_nutrition


def _validate_legacy(connection) -> None:
    if connection.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        raise ValueError("もぐちょのマスターDBではありません")
    if connection.execute("PRAGMA user_version").fetchone()[0] != 1:
        raise ValueError("移行対象はversion 1だけです")
    names = {r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    if names != set(TABLES) | {"ingredient_prices"}:
        raise ValueError("旧9テーブルが揃っていません")
    for table, expected in _expected_columns().items():
        actual = [(r["name"], r["type"], r["notnull"], r["pk"])
                  for r in connection.execute(f'PRAGMA table_info("{table}")')]
        if table == "recipes":
            if {r[0] for r in actual} != {r[0] for r in expected} | {"price_yen", "price_checked_at"}:
                raise ValueError("旧料理の列定義が一致しません")
            actual = [r for r in actual if r[0] not in {"price_yen", "price_checked_at"}]
        if actual != expected:
            raise ValueError(f"{table}の旧列定義が一致しません")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("旧DBの外部キーに不整合があります")
    if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("旧DBの整合性検査に失敗しました")


def _object(raw) -> dict:
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        return {}


def _recalculate_existing(connection) -> list[dict]:
    repository = MasterRepository(connection)
    metadata = connection.execute("SELECT remarks FROM dataset_metadata WHERE dataset_id='recipe-catalog'").fetchone()
    owned = _object(metadata[0]) if metadata else {}
    # 最新の標準カタログ結果にある料理だけが再有効化候補。引退済みや独自の無効料理は維持する。
    eligible = {r["recipe_id"] for r in owned.get("results", [])} & set(owned.get("owned_recipe_ids", []))
    archive_id = "schema-v1-recipe-sources"
    if connection.execute("SELECT 1 FROM dataset_metadata WHERE dataset_id=?", (archive_id,)).fetchone():
        raise ValueError("移行用出典アーカイブIDが既存データと衝突しています")
    original_sources = {r["recipe_id"]: r["nutrition_source"] for r in connection.execute("SELECT recipe_id,nutrition_source FROM recipe_nutrition")}
    # 独自形式の出典も失わないよう、旧計算記録は履歴として保存。新キャッシュからは参照しない。
    if original_sources:
        connection.execute("INSERT INTO dataset_metadata VALUES(?,?,?,?,?,?,?)", (
            archive_id, "v1料理栄養の出典履歴（再計算に使用しない）", "schema-v1",
            "repository:server-side/app/database/migration.py", "元の出典の利用条件を継承",
            int(datetime.now(timezone.utc).timestamp()*1000),
            json.dumps({"nutrition_sources": original_sources, "recipe_catalog_remarks": metadata[0] if metadata else None}, ensure_ascii=False)))
    results = []
    for row in connection.execute("SELECT * FROM recipes ORDER BY recipe_id").fetchall():
        recipe = dict(row)
        old = repository.get_recipe_nutrition(recipe["recipe_id"])
        source = _object(old["nutrition_source"]) if old else {}
        states = {i["ingredient_id"]: i for i in source.get("components", [])}
        components = []
        for item in repository.get_recipe_ingredients(recipe["recipe_id"]):
            material = repository.get_ingredient(item["ingredient_id"])
            food = repository.get_food_for_ingredient(item["ingredient_id"])
            state = states.get(item["ingredient_id"], {})
            basis = state.get("weight_basis", "prepared")
            if basis not in {"prepared", "raw_input"}:
                raise ValueError("旧料理の材料状態が不正です")
            components.append({"ingredient_id": item["ingredient_id"], "weight_g": item["weight_g"],
                               "name": state.get("name", material["name_ja"]), "weight_basis": basis,
                               "food_code": food["food_code"] if food else None})
        # 栄養の出典・配合条件だけを引き継ぎ、旧警告/価格経路/識別値はコピーしない。
        context = {key: source[key] for key in ("catalog_version", "catalog_sha256", "catalog_source",
                    "checked_on", "source_note", "serving_weight_note") if key in source}
        if old and not source:
            context["source_note"] = old["nutrition_source"]
        context["recipe_url"] = recipe["recipe_url"]
        context["migration"] = "schema-v1-to-v2"
        result = write_recipe_nutrition(repository, recipe["recipe_id"], components, context)
        result["is_active"] = result["is_active"] and bool(recipe["is_active"] or recipe["recipe_id"] in eligible)
        connection.execute("UPDATE recipes SET is_active=? WHERE recipe_id=?", (int(result["is_active"]), recipe["recipe_id"]))
        results.append(result)
    if metadata:
        owned["results"] = [r for r in results if r["recipe_id"] in eligible]
        connection.execute("UPDATE dataset_metadata SET remarks=? WHERE dataset_id='recipe-catalog'",
                           (json.dumps(owned, ensure_ascii=False),))
    return results


def migrate_database(database: str | Path) -> dict:
    with database_connection(database, read_only=False) as connection, transaction(connection):
        _validate_legacy(connection)
        connection.execute("DROP TABLE ingredient_prices")
        connection.execute("DROP INDEX idx_recipes_active_price")
        connection.execute("ALTER TABLE recipes DROP COLUMN price_yen")
        connection.execute("ALTER TABLE recipes DROP COLUMN price_checked_at")
        connection.execute("CREATE INDEX idx_recipes_active ON recipes(is_active, recipe_id)")
        results = _recalculate_existing(connection)
        connection.execute("PRAGMA user_version = 2")
        validate_database(connection)
        if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("移行後の整合性検査に失敗しました")
        return {"schema_version": 2, "tables": MasterRepository(connection).counts(), "results": results}

"""MLの安定IDと、日本語表示名・調理状態付き食品対応を管理する。"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator

from app.config import SERVER_ROOT
from app.materials.foods import upsert_rows
from app.schemas.common import ContractModel, NonEmptyString, Nutrition

CATALOG_DIR = SERVER_ROOT / "seed/materials"


class FoodComponent(ContractModel):
    food_code: NonEmptyString
    expected_food_name: NonEmptyString
    grams_per_100g: float = Field(gt=0, le=100, allow_inf_nan=False)


class CatalogIngredient(ContractModel):
    index: int = Field(ge=0, le=54)
    ingredient_id: NonEmptyString
    name_en: NonEmptyString
    name_ja: NonEmptyString
    source_dataset: Literal["nutrition5k"]
    source_ingredient_id: NonEmptyString
    food_code: str | None
    mapping_type: Literal["direct", "approximate"] | None
    expected_food_name: NonEmptyString | None
    notes: NonEmptyString
    components: list[FoodComponent] = Field(default_factory=list)

    @model_validator(mode="after")
    def mapping_complete(self) -> Self:
        if len({self.food_code is None, self.mapping_type is None, self.expected_food_name is None}) != 1:
            raise ValueError("未対応には食品番号・対応区分・食品名をすべてnullにしてください")
        if self.components and (self.mapping_type != "approximate" or
                self.food_code != f"hackathon:{self.ingredient_id}" or
                sum(c.grams_per_100g for c in self.components) > 100.000001):
            raise ValueError("概算配合は専用ID・approximate・合計100g以下で指定してください")
        return self


class Catalog(ContractModel):
    version: NonEmptyString
    ml_labels_sha256: NonEmptyString
    ingredients: list[CatalogIngredient] = Field(min_length=55, max_length=55)

    @model_validator(mode="after")
    def unique_labels(self) -> Self:
        if sorted(row.index for row in self.ingredients) != list(range(55)):
            raise ValueError("材料indexは0〜54を一意に揃えてください")
        for field in ("ingredient_id", "source_ingredient_id"):
            if len({getattr(row, field) for row in self.ingredients}) != 55:
                raise ValueError(f"{field}が重複しています")
        return self


def read_catalog(path: Path = CATALOG_DIR / "catalog.json") -> Catalog:
    return Catalog.model_validate_json(path.read_text(encoding="utf-8"))


def validate_ml_labels(catalog: Catalog, path: Path) -> None:
    expected = sorted(catalog.ingredients, key=lambda item: item.index)
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if hashlib.sha256(path.read_bytes()).hexdigest() != catalog.ml_labels_sha256:
            raise ValueError("ML材料CSVの版がカタログと異なります")
    else:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data["ingredients"]
    if len(rows) != 55:
        raise ValueError("MLラベル数が55ではありません")
    if any(isinstance(row.get("index"), bool) or str(row.get("index")) not in {str(i) for i in range(55)} for row in rows):
        raise ValueError("MLラベルのindexが0〜54の整数ではありません")
    rows = sorted(rows, key=lambda row: int(row["index"]))
    if [int(row["index"]) for row in rows] != list(range(55)) or [
            row["ingredient_id"] for row in rows] != [row.ingredient_id for row in expected]:
        raise ValueError("MLラベルのindex/材料IDがカタログと一致しません")


def import_catalog(connection, catalog: Catalog) -> None:
    ids = {row.ingredient_id for row in catalog.ingredients}
    existing = {r[0] for r in connection.execute("SELECT ingredient_id FROM ingredients WHERE is_model_supported=1")}
    if existing - ids:
        raise ValueError("DBに別のモデル材料IDがあります。版の移行を確認してください")
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    ingredients, mappings = [], []
    for item in catalog.ingredients:
        if item.components:
            _import_approximation(connection, item)
        ingredients.append({"ingredient_id": item.ingredient_id, "name_en": item.name_en,
                            "name_ja": item.name_ja, "source_dataset": item.source_dataset,
                            "source_ingredient_id": item.source_ingredient_id, "is_active": 1,
                            "is_model_supported": 1, "remarks": item.notes})
        if item.food_code:
            food = connection.execute("SELECT food_name FROM foods WHERE food_code=?", (item.food_code,)).fetchone()
            if food is None or food[0] != item.expected_food_name:
                raise ValueError(f"{item.ingredient_id}: 食品番号/食品名が採用表と一致しません")
            mappings.append({"ingredient_id": item.ingredient_id, "food_code": item.food_code,
                             "mapping_type": item.mapping_type, "notes": item.notes, "updated_at": now})
    upsert_rows(connection, "ingredients", ingredients)
    connection.executemany("DELETE FROM ingredient_food_mappings WHERE ingredient_id=?", [(i,) for i in ids])
    upsert_rows(connection, "ingredient_food_mappings", mappings)
    connection.executemany("""UPDATE recipes SET is_active=0 WHERE recipe_id IN
        (SELECT recipe_id FROM recipe_ingredients WHERE ingredient_id=?)""", [(i,) for i in ids])
    connection.execute("""INSERT INTO dataset_metadata VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(dataset_id) DO UPDATE SET version=excluded.version,
        imported_at=excluded.imported_at, remarks=excluded.remarks""",
        ("ml-ingredients", "ML 55材料と食品対応", catalog.version,
         "repository:ml/labels/ingredients_v1.csv", "MLラベルはNutrition5k由来、食品対応は本プロジェクトで編集",
         now, json.dumps({"ml_labels_sha256": catalog.ml_labels_sha256,
                          "catalog_sha256": hashlib.sha256(catalog.model_dump_json().encode()).hexdigest(),
                          "mapped": len(mappings), "unmapped": 55-len(mappings)}, ensure_ascii=False)))


def _import_approximation(connection, item: CatalogIngredient) -> None:
    """完成品100gの固定配合。残りは吸水分。原食品の欠損は補完しない。"""
    rows = []
    for component in item.components:
        food = connection.execute("SELECT food_name FROM foods WHERE food_code=?", (component.food_code,)).fetchone()
        nutrition = connection.execute("SELECT * FROM food_nutrition WHERE food_code=?", (component.food_code,)).fetchone()
        if food is None or food[0] != component.expected_food_name or nutrition is None:
            raise ValueError(f"{item.ingredient_id}: 配合食品番号/食品名・栄養が採用表と一致しません")
        rows.append((component, nutrition))
    values = {}
    for field in Nutrition.model_fields:
        values[field] = (None if any(row[field] is None for _, row in rows) else
                         sum(row[field] * component.grams_per_100g / 100 for component, row in rows))
    upsert_rows(connection, "foods", [{"food_code": item.food_code, "food_group_code": "hackathon",
        "food_name": item.expected_food_name, "cooking_state": "標準配合による概算・完成品100g",
        "refuse_percent": 0., "remarks": item.notes}])
    upsert_rows(connection, "food_nutrition", [{"food_code": item.food_code, **values,
        "value_flags_json": json.dumps({field: {"estimated": True, "missing": value is None,
            "annotation": "ハッカソン用固定配合。日本食品標準成分表（八訂）増補2023年から算出"}
            for field, value in values.items()}, ensure_ascii=False)}])


def material_coverage(connection) -> list[dict]:
    return [dict(row) for row in connection.execute("""SELECT i.ingredient_id, i.name_ja,
        m.food_code, f.food_name, f.cooking_state, m.mapping_type,
        i.remarks AS mapping_reason
        FROM ingredients i LEFT JOIN ingredient_food_mappings m USING(ingredient_id)
        LEFT JOIN foods f USING(food_code)
        WHERE i.is_model_supported=1 ORDER BY i.ingredient_id""")]

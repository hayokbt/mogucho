"""CLIから呼ぶ取込単位。途中失敗時は既存マスターと料理状態を戻す。"""
from pathlib import Path
import json

from app.database.connection import database_connection, transaction, validate_database
from app.materials.catalog import import_catalog, material_coverage, read_catalog, validate_ml_labels
from app.materials.foods import import_foods
from app.materials.prices import import_prices, read_price_book


def import_food_database(database: Path, source_dir: Path) -> dict:
    with database_connection(database, read_only=False) as connection:
        validate_database(connection)
        with transaction(connection):
            count = import_foods(connection, source_dir)
        return {"foods": count}


def import_material_database(database: Path, source_dir: Path, *, labels: Path | None = None) -> dict:
    catalog, price_book = read_catalog(), read_price_book()
    if labels:
        validate_ml_labels(catalog, labels)
    with database_connection(database, read_only=False) as connection:
        validate_database(connection)
        with transaction(connection):
            import_catalog(connection, catalog)
            missing = import_prices(connection, source_dir, catalog, price_book)
        coverage = material_coverage(connection)
    for row in coverage:
        row["price_missing_reason"] = missing.get(row["ingredient_id"])
        details = json.loads(row["price_details"]) if row["price_details"] else {}
        binding = next(b for b in price_book.bindings if b.ingredient_id == row["ingredient_id"])
        path = price_book.resolve(binding.material_id) if binding.material_id else None
        row["purchase_material_id"] = path.purchase.material_id if path else None
        row["processing_path"] = [step.material_id for step in path.steps] if path else []
        row["price_category"] = path.purchase.category if path else None
        row["price_variant"] = path.purchase.variant if path else None
        row["price_deferred_kind"] = (binding.deferred_kind or ("conversion" if path.yield_ratio is None else "source")) if row["price_yen"] is None else None
        row["price_complete"] = details.get("cost_complete") if row["price_yen"] is not None else None
    return {"ingredients": len(coverage), "mapped": sum(r["food_code"] is not None for r in coverage),
            "priced": sum(r["price_yen"] is not None for r in coverage),
            "fully_priced": sum(r["price_complete"] is True for r in coverage),
            "partial_prices": sum(r["price_complete"] is False for r in coverage),
            "internal_materials": len(price_book.purchase_materials) + len(price_book.processes),
            "coverage": coverage}

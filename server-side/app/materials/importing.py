"""CLIから呼ぶ取込単位。途中失敗時は既存マスターと料理状態を戻す。"""
from pathlib import Path

from app.database.connection import database_connection, transaction, validate_database
from app.materials.catalog import import_catalog, material_coverage, read_catalog, validate_ml_labels
from app.materials.foods import import_foods


def import_food_database(database: Path, source_dir: Path) -> dict:
    with database_connection(database, read_only=False) as connection:
        validate_database(connection)
        with transaction(connection):
            count = import_foods(connection, source_dir)
        return {"foods": count}


def import_material_database(database: Path, *, labels: Path | None = None) -> dict:
    catalog = read_catalog()
    if labels:
        validate_ml_labels(catalog, labels)
    with database_connection(database, read_only=False) as connection:
        validate_database(connection)
        with transaction(connection):
            import_catalog(connection, catalog)
        coverage = material_coverage(connection)
    return {"ingredients": len(coverage), "mapped": sum(r["food_code"] is not None for r in coverage),
            "coverage": coverage}

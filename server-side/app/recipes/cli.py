"""料理マスター再計算CLI。DBを暗黙生成しない。"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

from app.config import Settings
from app.recipes.catalog import DEFAULT_CATALOG
from app.recipes.rebuild import rebuild_recipe_database


def main() -> int:
    parser = argparse.ArgumentParser(description="標準料理seedから1人前の栄養を再計算")
    parser.add_argument("--db", type=Path, default=Settings.from_env().database_path)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    args = parser.parse_args()
    try:
        result = rebuild_recipe_database(args.db, catalog_path=args.catalog)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"料理再計算失敗: {error}", file=sys.stderr)
        return 1

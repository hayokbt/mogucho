"""料理マスター再計算CLI。DBを暗黙生成しない。"""
import argparse
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys

from app.config import Settings
from app.recipes.catalog import DEFAULT_CATALOG
from app.recipes.rebuild import rebuild_recipe_database


def main() -> int:
    parser = argparse.ArgumentParser(description="標準料理seedから1人前の栄養・材料費を再計算")
    parser.add_argument("--db", type=Path, default=Settings.from_env().database_path)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--as-of", type=date.fromisoformat, help="価格の判定日YYYY-MM-DD（既定:日本時間の今日）")
    parser.add_argument("--require-complete", action="store_true", help="価格未計算の料理があれば全体をロールバック")
    args = parser.parse_args()
    try:
        result = rebuild_recipe_database(args.db, catalog_path=args.catalog, as_of=args.as_of,
                                         require_complete=args.require_complete)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"料理再計算失敗: {error}", file=sys.stderr)
        return 1

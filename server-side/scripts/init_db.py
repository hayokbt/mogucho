"""DB初期化のCLI。スキーマ/CSV取込の実処理はapp.databaseへ委譲する。"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

# `python scripts/init_db.py`でもappを解決する。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import SERVER_ROOT, Settings
from app.database.initialization import initialize_database


def main() -> int:
    parser = argparse.ArgumentParser(description="共通マスターDBを新規作成（既存DBは上書きしない）")
    parser.add_argument("--db", type=Path, help="生成先。省略時はMOGUCHO_DB_PATHまたはdata/food_master.db")
    parser.add_argument("--seed-dir", type=Path, default=SERVER_ROOT / "seed", help="任意のtable名.csvを置く場所")
    args = parser.parse_args()
    path = args.db or Settings.from_env().database_path
    try:
        counts = initialize_database(path, seed_dir=args.seed_dir)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"初期化できませんでした: {exc}\n")
    print(json.dumps({"database": str(path.resolve()), "tables": counts}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

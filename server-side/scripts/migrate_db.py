"""価格付きv1マスターDBから栄養専用v2へ明示的に移行する。"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.migration import migrate_database


def main() -> int:
    parser = argparse.ArgumentParser(description="既存マスターDBのv1→v2移行（新規生成・上書き初期化はしない）")
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(migrate_database(args.db), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        print(f"DB移行失敗: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

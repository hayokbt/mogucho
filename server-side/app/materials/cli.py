"""材料データ用CLIの引数とエラー表示。業務処理は各モジュールへ委譲。"""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
from urllib.error import URLError
from zipfile import BadZipFile

from app.config import SERVER_ROOT, Settings
from app.materials.importing import import_food_database, import_material_database
from app.materials.sources import download_sources


def main(action: str) -> int:
    parser = argparse.ArgumentParser(description={
        "download": "固定した公式食品成分資料を取得（既存ファイルは検証）",
        "foods": "更新済み食品成分表を既存DBへ取り込む（料理は再計算待ちにする）",
        "materials": "ML55材料・食品対応を既存DBへ取り込む",
    }[action])
    if action != "materials":
        parser.add_argument("--source-dir", type=Path, default=SERVER_ROOT / "data/sources")
    if action != "download":
        parser.add_argument("--db", type=Path, default=Settings.from_env().database_path)
    if action == "materials":
        parser.add_argument("--labels", type=Path, help="Bの材料CSVまたはingredient_labels.jsonも照合")
    args = parser.parse_args()
    try:
        if action == "download":
            result = {"files": download_sources(args.source_dir)}
        elif action == "foods":
            result = import_food_database(args.db, args.source_dir)
        else:
            result = import_material_database(args.db, labels=args.labels)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, sqlite3.Error, URLError, BadZipFile) as error:
        print(f"取込失敗: {error}", file=sys.stderr)
        return 1

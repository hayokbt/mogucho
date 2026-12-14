"""保存済みのML出力JSONで材料計算を確認するCLI。推論や履歴保存は行わない。"""
import argparse
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys
from uuid import uuid4

from app.config import Settings
from app.database.connection import database_connection, validate_database
from app.database.repositories import MasterRepository
from app.services.analysis import calculate_analysis


def main() -> int:
    parser = argparse.ArgumentParser(description="food_ml.PredictionResult形式のJSONから栄養・材料費を計算")
    parser.add_argument("--db", type=Path, default=Settings.from_env().database_path)
    parser.add_argument("--prediction", type=Path, required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, help="価格の確認基準日YYYY-MM-DD（既定:日本時間の今日）")
    args = parser.parse_args()
    try:
        prediction = json.loads(args.prediction.read_text(encoding="utf-8"))
        with database_connection(args.db) as connection:
            validate_database(connection)
            result = calculate_analysis(MasterRepository(connection), prediction,
                                        analysis_id=str(uuid4()), as_of=args.as_of)
        print(result.model_dump_json(indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"計算失敗: {error}", file=sys.stderr)
        return 1

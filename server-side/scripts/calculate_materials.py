"""ML出力を使う栄養・価格計算の入口。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.calculation_cli import main

if __name__ == "__main__":
    raise SystemExit(main())

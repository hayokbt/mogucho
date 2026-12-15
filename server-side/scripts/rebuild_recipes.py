"""料理マスター・栄養・材料費再計算の短い入口。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recipes.cli import main

if __name__ == "__main__":
    raise SystemExit(main())

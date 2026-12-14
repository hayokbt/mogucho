"""ML55材料・食品対応・価格の取込入口。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.materials.cli import main

if __name__ == "__main__":
    raise SystemExit(main("materials"))

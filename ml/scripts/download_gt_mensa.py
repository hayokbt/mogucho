"""GT_Mensa_2025（外部評価専用のデータ）の、評価に必要なファイルだけをダウンロードする。

使い方（ml フォルダで）:
  uv run scripts/download_gt_mensa.py

git clone しない理由: 元のリポジトリには名前に「:」が入ったファイルがあり、Windows では展開できないため。
評価に使う 正解表（labels_flat.csv）と写真200枚（約20MB）、データのライセンスだけを取ってくる。
出力（Git対象外）: data/gt_mensa/labels_flat.csv, data/gt_mensa/GT_Mensa_2025/resized_images/001.jpg …
データの出典: GT_Mensa_2025（Marchetti et al., Nutrients 2026, CC BY 4.0）
  https://github.com/Metabolic-Intelligence-Lab/vlm-food-benchmark
"""
import argparse
import csv
import time
import urllib.request
from pathlib import Path

RAW = "https://raw.githubusercontent.com/Metabolic-Intelligence-Lab/vlm-food-benchmark/main/"


def fetch(rel: str, out_root: Path) -> Path:
    dest = out_root / rel
    if dest.exists() and dest.stat().st_size > 0:
        return dest  # もうある
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            urllib.request.urlretrieve(RAW + rel, dest)
            return dest
        except OSError:
            if attempt == 2:
                raise
            time.sleep(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/gt_mensa")
    args = ap.parse_args()
    out = Path(args.out)

    for rel in ["labels_flat.csv", "LICENSE-DATA", "README.md"]:
        fetch(rel, out)
    with open(out / "labels_flat.csv", encoding="utf-8", newline="") as f:
        images = sorted({r["image"] for r in csv.DictReader(f)})
    for k, name in enumerate(images, 1):
        fetch(f"GT_Mensa_2025/resized_images/{name}", out)
        if k % 50 == 0 or k == len(images):
            print(f"  写真 {k}/{len(images)}")
    print(f"完了: {out}（正解表と写真 {len(images)}枚）")


if __name__ == "__main__":
    main()

"""datasetの動作確認: 写真と正解が正しく組になって読めるかを見る。

使い方（ml フォルダで）:
  uv run scripts/check_dataset.py
"""
import argparse
import time

import torch
from torch.utils.data import DataLoader

from food_ml.preprocessing import WEIGHT_SCALE_G, Nutrition5kDataset


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processed", default="data/processed/nutrition5k_v1")
    ap.add_argument("--images", default="data/nutrition5k/imagery/realsense_overhead")
    args = ap.parse_args()

    # 1. 3つの split が読めるか・皿の数は合っているか
    sets = {s: Nutrition5kDataset(args.processed, args.images, s, train=(s == "train"))
            for s in ["train", "val", "test"]}
    for s, ds in sets.items():
        missing = [d for i, d in enumerate(ds.dish_ids) if not ds.image_path(i).exists()]
        print(f"{s:5s}: {len(ds):4d}皿  写真なし {len(missing)}皿")
    train = sets["train"]
    print(f"材料の数: {len(train.ingredient_ids)}（先頭: {train.ingredient_ids[:3]}）")

    # 2. 1皿ぶんの中身の形
    image, present, weight, other = train[0]
    print(f"\n1皿目 {train.dish_ids[0]}")
    print(f"  image {tuple(image.shape)}  値の範囲 {image.min():.2f}〜{image.max():.2f}")
    print(f"  present {tuple(present.shape)}  ある材料 {int(present.sum())}種")
    print(f"  weight {tuple(weight.shape)}  合計 {weight.sum() * WEIGHT_SCALE_G:.1f}g")
    print(f"  other {tuple(other.shape)}  {other.item() * WEIGHT_SCALE_G:.1f}g")

    # 3. 重さの分布（100g単位にした後の数字が 0〜数 に収まっているか）
    w = train.weight[train.present > 0]
    q = torch.quantile(w, torch.tensor([0.5, 0.9, 0.99]))
    print("\n重さ（100g単位, 1皿1材料, 0gを除く）")
    print(f"  中央値 {q[0]:.2f}  90% {q[1]:.2f}  99% {q[2]:.2f}  最大 {w.max():.2f}")
    o = train.other.squeeze(1)
    print(f"その他（100g単位）  中央値 {o.median():.2f}  最大 {o.max():.2f}")

    # 4. まとめて読む速さ（学習ではこれを何百回もくり返す）
    loader = DataLoader(train, batch_size=32, shuffle=True, num_workers=0)
    t = time.perf_counter()
    batch = next(iter(loader))
    print(f"\n32皿をまとめて読む: {time.perf_counter() - t:.1f}秒  image {tuple(batch[0].shape)}")
    print("OK")


if __name__ == "__main__":
    main()

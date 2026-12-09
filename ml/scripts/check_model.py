"""modelの動作確認: 写真を入れて、3つの出力が正しい形で出てくるかを見る（まだ学習はしない）。

使い方（ml フォルダで）:
  uv run scripts/check_model.py
初回はImageNetの学習済み重み（約45MB）をダウンロードする。
"""
import argparse
import time

import torch
from torch.utils.data import DataLoader

from food_ml.models import IngredientModel
from food_ml.preprocessing import WEIGHT_SCALE_G, Nutrition5kDataset


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processed", default="data/processed/nutrition5k_v1")
    ap.add_argument("--images", default="data/nutrition5k/imagery/realsense_overhead")
    ap.add_argument("--no-pretrained", action="store_true", help="学習済み重みを使わない（ネットにつながらないとき用）")
    args = ap.parse_args()

    ds = Nutrition5kDataset(args.processed, args.images, "val")
    n = len(ds.ingredient_ids)
    model = IngredientModel(n, pretrained=not args.no_pretrained)
    total = sum(p.numel() for p in model.parameters())
    head = sum(p.numel() for p in model.head_parameters())
    print(f"材料数 N = {n}")
    print(f"重みの数: 全体 {total:,}  うち出力層 {head:,}")

    # 1. 4皿をまとめて入れて、出力の形を見る
    images, present, weight, other = next(iter(DataLoader(ds, batch_size=4)))
    model.eval()
    with torch.inference_mode():
        logits, w, o = model(images)
    print(f"\n入力 images {tuple(images.shape)}")
    print(f"出力 presence_logits {tuple(logits.shape)}  weights {tuple(w.shape)}  other {tuple(o.shape)}")
    scores = torch.sigmoid(logits)
    print(f"スコアの範囲 {scores.min():.2f}〜{scores.max():.2f}（まだ学習前なので、でたらめでよい）")
    print(f"重さの最小値 {w.min() * WEIGHT_SCALE_G:.2f}g（0以上になっていればよい）")

    # 2. CPUで1枚あたり何秒かかるか（C・AのPCはCPUで動かす）
    one = images[:1]
    with torch.inference_mode():
        model(one)  # 1回目は準備で遅いので、測らない
        t = time.perf_counter()
        for _ in range(5):
            model(one)
    print(f"\nCPUで1枚の推論: {(time.perf_counter() - t) / 5 * 1000:.0f}ミリ秒")

    # 3. GPUが使えるか（学習はGPUで行う）
    print(f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'なし'}")
    print("OK")


if __name__ == "__main__":
    main()

"""モデルを学習させる。valの損失が一番小さかった時点の重みを保存する。

使い方（ml フォルダで）:
  小さく試す（32皿だけを覚えられるか。損失がどんどん下がればOK）:
    uv run scripts/train.py --name smoke --limit 32 --head-epochs 0 --epochs 30
  本番:
    uv run scripts/train.py --name r18_v1
  改善を試す（例: 総重量の採点＋強いデータ拡張＋unused皿の追加）:
    uv run scripts/train.py --name r18_v2 --total-loss 1 --aug strong --add-unused
  モデル構造を変える（resnet18 / resnet34 / resnet50 / convnext_tiny / efficientnet_v2_s）:
    uv run scripts/train.py --name r50_v1 --arch resnet50 --total-loss 1 --aug strong --add-unused
  横から撮った写真も使う（先に scripts/download_side_frames.py）:
    uv run scripts/train.py --name r50_v3 --arch resnet50 --total-loss 1 --aug strong --add-unused --weight-mode conditional --side-frames data/nutrition5k/side_frames
  重さを「のっている材料だけ」で採点する（v1.1.0〜）:
    uv run scripts/train.py --name r50_v2 --arch resnet50 --total-loss 1 --aug strong --add-unused --weight-mode conditional

流れ:
  1. 出力層だけを学習（--head-epochs 回）。特徴抽出部（ResNetなど）は固定
  2. 全体を学習（--epochs 回まで）。特徴抽出部は出力層より小さい学習率で少しずつ
     valの損失が --patience 回続けて良くならなければ、そこで止める（早期終了）
出力（Git対象外）: artifacts/runs/<name>/ に best.pth（重み）、history.csv（成績の記録）、run_config.json（設定）
"""
import argparse
import csv
import json
import random
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset

from food_ml.models import ARCHITECTURES, WEIGHT_MODES, IngredientModel
from food_ml.preprocessing import AUG_CHOICES, IMAGE_SIZE, WEIGHT_SCALE_G, Nutrition5kDataset
from food_ml.training import evaluate, train_one_epoch


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="この学習の名前（保存先フォルダ名）")
    ap.add_argument("--processed", default="data/processed/nutrition5k_v1")
    ap.add_argument("--images", default="data/nutrition5k/imagery/realsense_overhead")
    ap.add_argument("--out", default="artifacts/runs")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--head-epochs", type=int, default=3, help="出力層だけを学習する回数")
    ap.add_argument("--epochs", type=int, default=30, help="全体を学習する最大回数")
    ap.add_argument("--lr-head", type=float, default=1e-3, help="出力層の学習率（1回に直す幅）")
    ap.add_argument("--lr-backbone", type=float, default=1e-4, help="特徴抽出部（ResNetなど）の学習率")
    ap.add_argument("--weight-decay", type=float, default=1e-4)
    ap.add_argument("--patience", type=int, default=5, help="早期終了: 何回続けて良くならなければ止めるか")
    ap.add_argument("--limit", type=int, default=0, help="0より大きいと、trainの先頭からこの皿数だけ使う（試運転用）")
    ap.add_argument("--workers", type=int, default=4, help="写真を読む並列数")
    ap.add_argument("--total-loss", type=float, default=0.0,
                    help="総重量のずれを採点に入れる強さ（0なら入れない。1くらいから試す）")
    ap.add_argument("--aug", default="basic", choices=AUG_CHOICES, help="データ拡張の強さ（photo: スマホ写真との違いに慣れさせる）")
    ap.add_argument("--add-unused", action="store_true",
                    help="②で unused にした公式分割外の皿（Cafe2）も練習に使う（testとは無関係）")
    ap.add_argument("--arch", default="resnet18", choices=list(ARCHITECTURES), help="モデル構造")
    ap.add_argument("--weight-mode", default="marginal", choices=WEIGHT_MODES,
                    help="材料別重量の学び方。conditional: のっている材料の重さだけ採点（重さが軽めに出るのを防ぐ）")
    ap.add_argument("--side-frames", default=None,
                    help="横からの写真のフォルダ（例: data/nutrition5k/side_frames）。trainだけに使う")
    ap.add_argument("--side-prob", type=float, default=0.5,
                    help="--side-frames のとき、真上の写真の代わりに横からの写真を使う確率")
    ap.add_argument("--dropout", type=float, default=0.2, help="出力層の前のDropoutの割合")
    ap.add_argument("--no-pretrained", action="store_true", help="学習済み重みを使わない（ネットにつながらないとき用）")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out = Path(args.out) / args.name
    out.mkdir(parents=True, exist_ok=True)

    train_splits = ("train", "unused") if args.add_unused else "train"
    train_ds = Nutrition5kDataset(args.processed, args.images, train_splits, train=True, aug=args.aug,
                                  min_total_g=5.0, side_frames_dir=args.side_frames,
                                  side_prob=args.side_prob if args.side_frames else 0.0)
    val_ds = Nutrition5kDataset(args.processed, args.images, "val")
    num_ingredients = len(train_ds.ingredient_ids)
    if args.limit > 0:
        # 試運転: 同じ皿を練習にも小テストにも使い、「覚えられるか」だけを見る
        train_ds = Subset(train_ds, range(args.limit))
        val_ds = Subset(Nutrition5kDataset(args.processed, args.images, "train"), range(args.limit))
    loader_args = dict(batch_size=args.batch_size, num_workers=args.workers,
                       pin_memory=device.type == "cuda", persistent_workers=args.workers > 0)
    train_loader = DataLoader(train_ds, shuffle=True, drop_last=args.limit == 0, **loader_args)
    val_loader = DataLoader(val_ds, shuffle=False, **loader_args)

    model = IngredientModel(num_ingredients, architecture=args.arch, pretrained=not args.no_pretrained,
                            dropout=args.dropout).to(device)
    scaler = torch.amp.GradScaler("cuda") if device.type == "cuda" else None

    run_config = {"architecture": args.arch, "image_size": IMAGE_SIZE,
                  "weight_scale_g": WEIGHT_SCALE_G, "num_ingredients": num_ingredients,
                  "train_dishes": len(train_ds), "val_dishes": len(val_ds), "device": str(device),
                  **vars(args)}
    (out / "run_config.json").write_text(json.dumps(run_config, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"device={device}  train {len(train_ds)}皿 / val {len(val_ds)}皿  保存先 {out}")

    history = []
    best_loss, best_epoch, bad = float("inf"), 0, 0

    def run_epoch(stage, epoch, optimizer, scheduler=None):
        nonlocal best_loss, best_epoch, bad
        t = time.perf_counter()
        tr = train_one_epoch(model, train_loader, optimizer, device, scaler, args.total_loss, args.weight_mode)
        if scheduler is not None:
            scheduler.step()
        va = evaluate(model, val_loader, device, total_weight=args.total_loss, weight_mode=args.weight_mode)
        improved = va["loss"] < best_loss
        if improved:
            best_loss, best_epoch, bad = va["loss"], epoch, 0
            torch.save(model.state_dict(), out / "best.pth")
        else:
            bad += 1
        row = {"epoch": epoch, "stage": stage,
               "train_loss": round(tr["loss"], 4), "val_loss": round(va["loss"], 4),
               "val_presence": round(va["presence"], 4), "val_weight": round(va["weight"], 4),
               "val_other": round(va["other"], 4), "val_f1@0.5": round(va["f1"], 3),
               "val_total_mae_g": round(va["total_mae_g"], 1),
               "val_total_mae_g_keep_all": round(va["total_mae_g_keep_all"], 1),
               "sec": round(time.perf_counter() - t)}
        history.append(row)
        print(f"[{stage}] {epoch:3d}  train {row['train_loss']:.3f}  val {row['val_loss']:.3f}  "
              f"F1 {row['val_f1@0.5']:.3f}  総重量誤差 {row['val_total_mae_g']:.0f}g"
              f"（keep_all {row['val_total_mae_g_keep_all']:.0f}g）  "
              f"{row['sec']}秒{'  ← 保存' if improved else ''}")

    # 1. 出力層だけを学習
    for p in model.backbone.parameters():
        p.requires_grad = False
    opt = torch.optim.AdamW(model.head_parameters(), lr=args.lr_head, weight_decay=args.weight_decay)
    epoch = 0
    for _ in range(args.head_epochs):
        epoch += 1
        run_epoch("head", epoch, opt)

    # 2. 全体を学習（学習率は少しずつ下げる: cosine）
    for p in model.backbone.parameters():
        p.requires_grad = True
    opt = torch.optim.AdamW([
        {"params": model.backbone.parameters(), "lr": args.lr_backbone},
        {"params": model.head_parameters(), "lr": args.lr_head},
    ], weight_decay=args.weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)
    bad = 0
    for _ in range(args.epochs):
        epoch += 1
        run_epoch("all", epoch, opt, sched)
        if bad >= args.patience:
            print(f"valの損失が{args.patience}回続けて良くならなかったので止めます")
            break

    with open(out / "history.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(history[0].keys()))
        w.writeheader()
        w.writerows(history)
    print(f"\n一番良かったのは {best_epoch} 回目（val損失 {best_loss:.3f}）。重み: {out / 'best.pth'}")


if __name__ == "__main__":
    main()

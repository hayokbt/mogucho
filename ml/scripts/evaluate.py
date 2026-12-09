"""学習したモデルを評価する。

使い方（ml フォルダで）:
  1. valで材料別の閾値を決め、成績を見る（何回やってもよい）
       uv run scripts/evaluate.py --run artifacts/runs/r18_v1
  2. 最後に1回だけ、公式testで成績をとる（valで決めた閾値をそのまま使う）
       uv run scripts/evaluate.py --run artifacts/runs/r18_v1 --split test --final

出力（run フォルダの中）:
  thresholds.json          … valで決めた材料別の閾値（testとpredictで使う）
  report_<split>.json      … 成績のまとめ（モデルと手抜き版）
  per_ingredient_<split>.csv … 材料ごとの閾値・皿数・F1・重量誤差
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from food_ml.evaluation import (baseline_predictions, collect_predictions, compute_metrics,
                                per_ingredient_table, tune_thresholds)
from food_ml.models import IngredientModel
from food_ml.preprocessing import WEIGHT_SCALE_G, Nutrition5kDataset


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="train.py の保存先（例: artifacts/runs/r18_v1）")
    ap.add_argument("--split", default="val", choices=["val", "test"])
    ap.add_argument("--final", action="store_true", help="testを使うときに必要（うっかり使わないため）")
    args = ap.parse_args()
    if args.split == "test" and not args.final:
        raise SystemExit("testは最後に1回だけ使います。本当に測るときは --final を付けてください")

    run = Path(args.run)
    cfg = json.loads((run / "run_config.json").read_text(encoding="utf-8"))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    ds = Nutrition5kDataset(cfg["processed"], cfg["images"], args.split)
    train_ds = Nutrition5kDataset(cfg["processed"], cfg["images"], "train")
    model = IngredientModel(cfg["num_ingredients"], architecture=cfg["architecture"], pretrained=False)
    model.load_state_dict(torch.load(run / "best.pth", map_location="cpu", weights_only=True))
    model.to(device)
    pred = collect_predictions(model, DataLoader(ds, batch_size=64, num_workers=4), device)
    base = baseline_predictions(train_ds, pred)

    if args.split == "val":
        thresholds, global_th = tune_thresholds(pred["score"], pred["present"])
        base_th, _ = tune_thresholds(base["score"], base["present"])
        (run / "thresholds.json").write_text(json.dumps({
            "decided_on": "val", "global_threshold": global_th,
            "thresholds": dict(zip(ds.ingredient_ids, thresholds.tolist())),
            "baseline_thresholds": base_th.tolist(),
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        th = json.loads((run / "thresholds.json").read_text(encoding="utf-8"))
        thresholds = np.array([th["thresholds"][i] for i in ds.ingredient_ids])
        base_th = np.array(th["baseline_thresholds"])
        global_th = th["global_threshold"]

    m = compute_metrics(pred, thresholds)
    m05 = compute_metrics(pred, np.full_like(thresholds, 0.5))
    b = compute_metrics(base, base_th)
    true_total = pred["true_weight_g"].sum(1) + pred["true_other_g"]
    train_total = (train_ds.weight.sum(1) + train_ds.other.squeeze(1)).numpy() * WEIGHT_SCALE_G
    b["total_mae_g_mean"] = float(np.abs(true_total - train_total.mean()).mean())

    report = {"split": args.split, "run": str(run), "global_threshold": global_th,
              "model": m, "model_threshold_0.5": m05, "baseline": b}
    (run / f"report_{args.split}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                                   encoding="utf-8")
    rows = per_ingredient_table(pred, thresholds, ds.ingredient_ids)
    with open(run / f"per_ingredient_{args.split}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"{args.split}: {m['dishes']}皿  （閾値はvalで決定、共通の閾値 {global_th}）")
    print(f"{'':22s}{'モデル':>10s}{'閾値0.5のまま':>14s}{'手抜き版':>10s}")
    for key, label in [("precision", "Precision"), ("recall", "Recall"), ("f1_micro", "F1（全体）"),
                       ("f1_macro", "F1（材料平均）")]:
        print(f"{label:22s}{m[key]:10.3f}{m05[key]:14.3f}{b[key]:10.3f}")
    print(f"{'材料重量の誤差 g':20s}{m['weight_mae_g']:10.1f}{m05['weight_mae_g']:14.1f}{b['weight_mae_g']:10.1f}")
    print(f"{'総重量の誤差 g (threshold)':18s}{m['total_mae_g_threshold']:10.1f}"
          f"{m05['total_mae_g_threshold']:14.1f}{b['total_mae_g_mean']:10.1f}")
    print(f"{'総重量の誤差 g (keep_all)':18s}{m['total_mae_g_keep_all']:10.1f}"
          f"{m05['total_mae_g_keep_all']:14.1f}{'':>10s}")
    print(f"（手抜き版の総重量は、毎回trainの平均 {train_total.mean():.0f}g と答えた場合）")
    print(f"保存: {run / f'report_{args.split}.json'}, {run / f'per_ingredient_{args.split}.csv'}")


if __name__ == "__main__":
    main()

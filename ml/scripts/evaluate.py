"""学習したモデルを評価する。

使い方（ml フォルダで）:
  1. valで材料別の閾値を決め、成績を見る（何回やってもよい）
       uv run scripts/evaluate.py --run artifacts/runs/r18_v1
  2. 最後に1回だけ、公式testで成績をとる（valで決めた閾値・後処理をそのまま使う）
       uv run scripts/evaluate.py --run artifacts/runs/r18_v1 --split test --final

後処理（v1.1.0 から。valで決めて thresholds.json に保存し、test・書き出し・predict で同じものを使う）:
  --tta flip4           : 反転4枚の答えを平均する（none で v1.0.0 と同じ1回だけ）
  --threshold-method    : shrink（材料別と共通の1本の間）/ per_ing（v1.0.0 のやり方）
  --no-blend            : 材料ごとの重さの補正をしない
  ※ val の成績は、判定ラインなどを決めたのと同じ皿で採点するので、甘めに出る。
    見ていない皿での見込みは scripts/compare_postprocess.py（valの交差検証）で確かめる。

出力（run フォルダの中）:
  thresholds.json          … valで決めた材料別の閾値と後処理（testとpredictで使う）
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

from food_ml.evaluation import (THRESHOLD_METHODS, apply_postprocess, baseline_predictions,
                                collect_predictions, compute_metrics, per_ingredient_table, train_weight_stats,
                                tune_blend, tune_thresholds)
from food_ml.models import TTA_FLIPS, load_run_model
from food_ml.preprocessing import WEIGHT_SCALE_G, Nutrition5kDataset


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="train.py の保存先（例: artifacts/runs/r18_v1）")
    ap.add_argument("--split", default="val", choices=["val", "test"])
    ap.add_argument("--final", action="store_true", help="testを使うときに必要（うっかり使わないため）")
    ap.add_argument("--tta", default="flip4", choices=list(TTA_FLIPS), help="valで決めるときだけ使う")
    ap.add_argument("--threshold-method", default="shrink", choices=THRESHOLD_METHODS,
                    help="valで決めるときだけ使う")
    ap.add_argument("--no-blend", action="store_true", help="材料ごとの重さを補正しない（valで決めるときだけ）")
    args = ap.parse_args()
    if args.split == "test" and not args.final:
        raise SystemExit("testは最後に1回だけ使います。本当に測るときは --final を付けてください")

    run = Path(args.run)
    cfg = json.loads((run / "run_config.json").read_text(encoding="utf-8"))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    ds = Nutrition5kDataset(cfg["processed"], cfg["images"], args.split)
    train_ds = Nutrition5kDataset(cfg["processed"], cfg["images"], "train")
    # 重さの補正に使う数字は、モデルが学習に使った皿（--add-unused なら unused も）から作る
    fit_splits = ("train", "unused") if cfg.get("add_unused") else "train"
    stats = train_weight_stats(Nutrition5kDataset(cfg["processed"], cfg["images"], fit_splits, min_total_g=5.0))
    model, _ = load_run_model(run)  # アンサンブルの run でもよい
    model.to(device)

    if args.split == "val":
        tta = args.tta
        pred_raw = collect_predictions(model, DataLoader(ds, batch_size=32, num_workers=4), device, tta,
                                       cfg.get("weight_mode", "marginal"))
        thresholds, global_th = tune_thresholds(pred_raw["score"], pred_raw["present"], args.threshold_method)
        alpha = 1.0 if args.no_blend else tune_blend(pred_raw, stats)
        base = baseline_predictions(train_ds, pred_raw)
        base_th, _ = tune_thresholds(base["score"], base["present"], args.threshold_method)
        (run / "thresholds.json").write_text(json.dumps({
            "decided_on": "val", "global_threshold": global_th,
            "thresholds": dict(zip(ds.ingredient_ids, thresholds.tolist())),
            "baseline_thresholds": base_th.tolist(),
            "postprocess": {
                "tta": tta,
                "threshold_method": args.threshold_method,
                "weight_blend": {"alpha": alpha, "total_mean_g": round(stats["total_mean_g"], 2),
                                 "median_g": dict(zip(ds.ingredient_ids, np.round(stats["median_g"], 2).tolist()))},
            },
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        th = json.loads((run / "thresholds.json").read_text(encoding="utf-8"))
        post = th.get("postprocess", {"tta": "none", "threshold_method": "per_ing", "weight_blend": None})
        tta = post["tta"]
        alpha = post["weight_blend"]["alpha"] if post["weight_blend"] else 1.0
        thresholds = np.array([th["thresholds"][i] for i in ds.ingredient_ids])
        base_th = np.array(th["baseline_thresholds"])
        global_th = th["global_threshold"]
        pred_raw = collect_predictions(model, DataLoader(ds, batch_size=32, num_workers=4), device, tta,
                                       cfg.get("weight_mode", "marginal"))
        base = baseline_predictions(train_ds, pred_raw)
    pred = apply_postprocess(pred_raw, alpha, stats)

    m = compute_metrics(pred, thresholds)
    m05 = compute_metrics(pred, np.full_like(thresholds, 0.5))
    b = compute_metrics(base, base_th)
    true_total = pred["true_weight_g"].sum(1) + pred["true_other_g"]
    train_total = (train_ds.weight.sum(1) + train_ds.other.squeeze(1)).numpy() * WEIGHT_SCALE_G
    b["total_mae_g_mean"] = float(np.abs(true_total - train_total.mean()).mean())

    m_raw = compute_metrics(pred_raw, thresholds)  # 重さの補正なし（比べる用）
    report = {"split": args.split, "run": str(run), "global_threshold": global_th, "tta": tta,
              "blend_alpha": alpha, "model": m, "model_no_blend": m_raw, "model_threshold_0.5": m05,
              "baseline": b}
    (run / f"report_{args.split}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                                   encoding="utf-8")
    rows = per_ingredient_table(pred, thresholds, ds.ingredient_ids)
    with open(run / f"per_ingredient_{args.split}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"{args.split}: {m['dishes']}皿  （閾値はvalで決定、共通の閾値 {global_th}、TTA {tta}、"
          f"重さの補正 alpha {alpha}）")
    print(f"{'':22s}{'モデル':>10s}{'閾値0.5のまま':>14s}{'手抜き版':>10s}")
    for key, label in [("precision", "Precision"), ("recall", "Recall"), ("f1_micro", "F1（全体）"),
                       ("f1_macro", "F1（材料平均）")]:
        print(f"{label:22s}{m[key]:10.3f}{m05[key]:14.3f}{b[key]:10.3f}")
    print(f"{'材料重量の誤差 g':20s}{m['weight_mae_g']:10.1f}{m05['weight_mae_g']:14.1f}{b['weight_mae_g']:10.1f}"
          f"   （補正なし {m_raw['weight_mae_g']:.1f}）")
    print(f"{'材料重量の RMSE g':19s}{m['weight_rmse_g']:10.1f}{m05['weight_rmse_g']:14.1f}{b['weight_rmse_g']:10.1f}")
    print(f"{'誤検出した材料の重さ g':16s}{m['false_positive_weight_mean_g']:10.1f}"
          f"{m05['false_positive_weight_mean_g']:14.1f}{b['false_positive_weight_mean_g']:10.1f}"
          f"   （のっていないのに出した材料に付いた重さの平均。小さいほど良い）")
    print(f"{'総重量の誤差 g (threshold)':18s}{m['total_mae_g_threshold']:10.1f}"
          f"{m05['total_mae_g_threshold']:14.1f}{b['total_mae_g_mean']:10.1f}")
    print(f"{'総重量の誤差 g (keep_all)':18s}{m['total_mae_g_keep_all']:10.1f}"
          f"{m05['total_mae_g_keep_all']:14.1f}{'':>10s}")
    print(f"{'総重量の誤差 g (predict)':18s}{m['total_mae_g_predict']:10.1f}"
          f"{m05['total_mae_g_predict']:14.1f}{'':>10s}")
    print(f"（手抜き版の総重量は、毎回trainの平均 {train_total.mean():.0f}g と答えた場合）")
    print(f"保存: {run / f'report_{args.split}.json'}, {run / f'per_ingredient_{args.split}.csv'}")


if __name__ == "__main__":
    main()

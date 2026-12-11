"""GT_Mensa_2025 で外部評価する（学習・閾値決めには使っていない、別の環境の写真）。

使い方（ml フォルダで）:
  1. データを取ってくる（初回だけ。約20MB。data/ はGit対象外）
       uv run scripts/download_gt_mensa.py
  2. 書き出したモデル一式で評価する（C・Aに渡すものと同じ predict の流れで推論する）
       uv run scripts/evaluate_gt_mensa.py --model-dir artifacts/export/ingredient_model/v1.1.0-dev

GT_Mensa_2025 について:
  イタリアの大学食堂のトレーを、スマホで撮った写真200枚。正解は料理ごと（例: "Boiled broccoli: 120g"）。
  Nutrition5k とは撮り方（固定カメラで真上 ↔ スマホ）も、料理の単位（材料 ↔ 料理）も違う。
  そこで labels/gt_mensa_mapping.csv で、55材料に1対1で対応づけられる料理だけを比べる。
  対応しない料理（パスタ・スープ・ヨーグルトなど）は比べない。何割を比べられたかも出す。

出す成績:
  見つけられた割合（recall）: 対応する料理がトレーにあるとき、その材料を「ある」と答えた割合
  当たりの割合の下限: 「ある」と答えた材料のうち、対応する料理がトレーにあったものの割合
                      （対応表にない料理に入っていた可能性があるので、本当の値はこれ以上）
  重さの誤差: use_weight=1 の料理で、モデルの重さ（その材料がのっていたら何g）と正解の差
              手抜き版（Nutrition5k train での真ん中の重さ）と比べる
  総重量の誤差: 写真の料理がすべて対応表で重さも比べられる写真だけで比べる（要件: 対象範囲が一致する画像）。
                トレー全体（飲み物を除く）との比較も参考に出す
  推論時間: 写真1枚あたりの predict の時間（--cpu で C・A のPCに近い条件）
  ※ 要件定義: 外部テストは最終評価専用。学習・閾値調整・モデル選択（どの版にするか）には使わない。
出力: <model-dir>/gt_mensa_report.json, gt_mensa_items.csv
データの出典: GT_Mensa_2025（Marchetti et al., Nutrients 2026, CC BY 4.0）。docs/data-sources.md に追記すること。
"""
import argparse
import collections
import csv
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from food_ml.inference import IngredientPredictor
from food_ml.preprocessing import WEIGHT_SCALE_G, Nutrition5kDataset

DRINKS = {"water", "coffee with milk", "pear juice"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", required=True, help="書き出したモデル一式のフォルダ")
    ap.add_argument("--mensa-dir", default="data/gt_mensa")
    ap.add_argument("--mapping", default="labels/gt_mensa_mapping.csv")
    ap.add_argument("--processed", default="data/processed/nutrition5k_v1", help="手抜き版の重さを作る用")
    ap.add_argument("--cpu", action="store_true")
    args = ap.parse_args()

    mensa = Path(args.mensa_dir)
    with open(mensa / "labels_flat.csv", encoding="utf-8", newline="") as f:
        items = [{"image": r["image"], "food": r["food"].strip().lower(), "portion_g": float(r["portion"])}
                 for r in csv.DictReader(f)]
    with open(args.mapping, encoding="utf-8", newline="") as f:
        mapping = {r["gt_food"].strip().lower(): r for r in csv.DictReader(f)}

    predictor = IngredientPredictor(args.model_dir, device="cpu" if args.cpu else None)
    ids = predictor.ingredient_ids
    col = {i: j for j, i in enumerate(ids)}
    unknown = {i for r in mapping.values() for i in r["ingredient_ids"].split("|") if i and i not in col}
    if unknown:
        raise SystemExit(f"対応表に、モデルにない材料IDがあります: {unknown}")

    # 手抜き版: Nutrition5k train で、その材料がのっているときの重さの真ん中の値
    train = Nutrition5kDataset(args.processed, ".", "train")
    w = train.weight.numpy() * WEIGHT_SCALE_G
    pres = train.present.numpy() > 0.5
    median_g = np.array([np.median(w[pres[:, j], j]) if pres[:, j].any() else 0.0 for j in range(len(ids))])

    images = sorted({it["image"] for it in items})
    print(f"GT_Mensa_2025: 写真 {len(images)}枚・料理 {len(items)}品 を推論します（版 {predictor.model_version}）")
    raw, seconds = {}, []
    for k, name in enumerate(images, 1):
        with Image.open(mensa / "GT_Mensa_2025" / "resized_images" / name) as img:
            img.load()
            t = time.perf_counter()
            r = predictor.predict_raw(img)
            seconds.append(time.perf_counter() - t)
        raw[name] = {"scores": r["scores"].numpy(), "grams": r["grams"].numpy(), "passed": r["passed"].numpy(),
                     "total": r["total_keep_all"]}
        if k % 50 == 0:
            print(f"  {k}/{len(images)}")

    rows, excluded = [], collections.Counter()
    hit_by_image = collections.defaultdict(set)  # 写真ごとの「対応する料理がある材料」
    for it in items:
        m = mapping.get(it["food"])
        if not m or not m["ingredient_ids"]:
            excluded[m["note"] if m and m["note"] else "55材料に1対1で対応しない料理（パスタ・スープなど）"] += 1
            continue
        cand = [col[i] for i in m["ingredient_ids"].split("|")]
        p = raw[it["image"]]
        best = max(cand, key=lambda j: p["scores"][j])  # 候補のうち一番スコアの高い材料で比べる
        hit_by_image[it["image"]].update(cand)
        row = {"image": it["image"], "food": it["food"], "ingredient_id": ids[best],
               "score": round(float(p["scores"][best]), 3), "found": bool(p["passed"][cand].any()),
               "true_g": it["portion_g"], "pred_g": None, "baseline_g": None}
        if m["use_weight"] == "1":
            row["pred_g"] = round(float(p["grams"][best]), 1)
            row["baseline_g"] = round(float(median_g[best]), 1)
        rows.append(row)

    # 当たりの割合の下限: 「ある」と答えた材料のうち、その写真に対応する料理があったもの
    n_pred = n_ok = 0
    wrong = collections.Counter()
    for name, p in raw.items():
        for j in np.flatnonzero(p["passed"]):
            n_pred += 1
            if j in hit_by_image[name]:
                n_ok += 1
            else:
                wrong[ids[j]] += 1

    wrows = [r for r in rows if r["pred_g"] is not None]
    err = np.array([r["pred_g"] - r["true_g"] for r in wrows])
    berr = np.array([r["baseline_g"] - r["true_g"] for r in wrows])
    true_total = collections.defaultdict(float)
    for it in items:
        if it["food"] not in DRINKS:
            true_total[it["image"]] += it["portion_g"]
    terr = np.array([raw[n]["total"] - true_total[n] for n in images])
    # 対象範囲が一致する写真: 飲み物以外の料理が、すべて重さも比べられる対応になっている写真
    full = [n for n in images if all(
        it["food"] in DRINKS or (mapping.get(it["food"]) and mapping[it["food"]]["ingredient_ids"]
                                 and mapping[it["food"]]["use_weight"] == "1")
        for it in items if it["image"] == n)]
    ferr = np.array([raw[n]["total"] - true_total[n] for n in full])
    # 範囲をそろえた合計: 写真ごとに、重さを比べられた料理だけの正解の合計と予測の合計を比べる
    # （同じ材料に対応する料理が1枚に2つあっても、予測の重さは1回だけ数える）
    sum_true, used = collections.defaultdict(float), collections.defaultdict(dict)
    for r in wrows:
        sum_true[r["image"]] += r["true_g"]
        used[r["image"]][r["ingredient_id"]] = r["pred_g"]
    serr = np.array([sum(used[n].values()) - sum_true[n] for n in sum_true])

    report = {
        "model_version": predictor.model_version, "images": len(images), "items": len(items),
        "items_compared": len(rows), "items_compared_weight": len(wrows),
        "excluded": dict(excluded.most_common()),
        "recall": float(np.mean([r["found"] for r in rows])) if rows else None,
        "precision_lower_bound": n_ok / max(n_pred, 1), "predicted_ingredients": n_pred,
        "most_common_unmatched_predictions": dict(wrong.most_common(10)),
        "recall_by_ingredient": {i: {"items": len(g), "recall": round(float(np.mean([r["found"] for r in g])), 3)}
                                 for i, g in sorted(_group(rows).items(), key=lambda kv: -len(kv[1]))},
        "weight_mae_g": float(np.abs(err).mean()) if len(err) else None,
        "weight_bias_g": float(err.mean()) if len(err) else None,
        "weight_mae_g_baseline": float(np.abs(berr).mean()) if len(berr) else None,
        "total_mae_g_matched_images": float(np.abs(ferr).mean()) if len(ferr) else None,
        "matched_images": len(full),
        "mapped_sum_mae_g": float(np.abs(serr).mean()) if len(serr) else None,
        "mapped_sum_bias_g": float(serr.mean()) if len(serr) else None,
        "mapped_sum_images": len(serr),
        "total_mae_g_whole_tray": float(np.abs(terr).mean()), "total_bias_g_whole_tray": float(terr.mean()),
        "true_total_mean_g": float(np.mean(list(true_total.values()))),
        "inference_ms_mean": 1000 * float(np.mean(seconds[1:] or seconds)),  # 1枚目は準備で遅いので除く
        "inference_device": str(predictor.device),
    }
    out = Path(args.model_dir)
    (out / "gt_mensa_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(out / "gt_mensa_items.csv", "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    print(f"\n比べられた料理: {len(rows)}/{len(items)}品（重さも比べたもの {len(wrows)}品）")
    print(f"見つけられた割合（recall）: {report['recall']:.3f}")
    print(f"当たりの割合の下限: {report['precision_lower_bound']:.3f}（「ある」と答えた {n_pred}個のうち）")
    print(f"  対応する料理がないのに多く答えた材料: {dict(wrong.most_common(5))}")
    if len(err):
        print(f"重さの誤差: モデル {report['weight_mae_g']:.1f}g（偏り {report['weight_bias_g']:+.1f}g）"
              f" / 手抜き版 {report['weight_mae_g_baseline']:.1f}g")
    if len(ferr):
        print(f"総重量の誤差（料理がすべて対応している写真 {len(full)}枚）: {report['total_mae_g_matched_images']:.0f}g"
              f"（偏り {ferr.mean():+.0f}g）")
    else:
        print("総重量の誤差: 料理がすべて対応している写真がないので比べられません")
    if len(serr):
        print(f"対応した料理だけの合計重量の誤差（{len(serr)}枚）: {report['mapped_sum_mae_g']:.0f}g"
              f"（偏り {report['mapped_sum_bias_g']:+.0f}g）")
    print(f"総重量の誤差（参考: 飲み物を除くトレー全体）: {report['total_mae_g_whole_tray']:.0f}g"
          f"（偏り {report['total_bias_g_whole_tray']:+.0f}g、正解の平均 {report['true_total_mean_g']:.0f}g）")
    print(f"推論時間: 1枚 {report['inference_ms_mean']:.0f}ミリ秒（{report['inference_device']}）")
    print("材料ごとの見つけられた割合:")
    for i, v in list(report["recall_by_ingredient"].items())[:12]:
        print(f"  {i:20s} {v['recall']:.2f}（{v['items']}品）")
    print(f"保存: {out / 'gt_mensa_report.json'}, {out / 'gt_mensa_items.csv'}")


def _group(rows):
    g = collections.defaultdict(list)
    for r in rows:
        g[r["ingredient_id"]].append(r)
    return g


if __name__ == "__main__":
    main()

"""学習し直さずにできる改善（判定ラインの選び方・重さの後処理・反転TTA）を、valだけで比べる。

使い方（ml フォルダで）:
  uv run scripts/compare_postprocess.py --run artifacts/runs/r50_v1

なぜ「valを5つに分ける」のか:
  判定ラインをval全体で決めてval全体で採点すると、自分で作った問題を自分で解くのと同じで、
  点数が良く見えすぎる（v1.0.0 では val F1 0.667 → test 0.573 と落ちた）。
  そこで val を5つに分け、「4つで判定ラインなどを決める → 残り1つで採点」を5回くり返す（交差検証）。
  分け方の運でぶれるので、分け方を変えて10回やり、平均を見る。testは使わない。

比べるもの:
  [A] 写真の見方（TTA: Test Time Augmentation）
      none  : 写真をそのまま1回見る（今のpredict）
      flip4 : そのまま・左右反転・上下反転・上下左右反転の4枚の答えを平均する（学習でも反転を見せている）
  [B] 判定ラインの選び方
      fixed_0.5     : 全材料 0.5（何も決めない）
      global        : 全材料共通の1本（F1が一番高いもの）
      per_ing_5     : 材料別（valに5皿以上ある材料だけ。v1.0.0 のやり方）
      per_ing_15    : 材料別（15皿以上ある材料だけ。少ない材料は共通の1本）
      shrink_10     : 材料別の値と共通の1本の間をとる。皿数が少ない材料ほど共通の1本に近づける
  [C] 材料ごとの重さ（実際にのっている材料についての平均誤差 g）
      model         : モデルの答えそのまま
      mean          : 手抜き版（trainでその材料がのっているときの平均）
      median        : 手抜き版（平均の代わりに真ん中の値。平均誤差を小さくするには真ん中の値が有利）
      median_scaled : median を、モデルが見積もった総重量に合わせて伸び縮みさせる
      blend         : model と median_scaled を混ぜる（混ぜる割合は4つ側で決める）
出力: 画面の表と、run フォルダの postprocess_val.json
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from food_ml.evaluation import THRESHOLD_GRID, _f1, collect_predictions, keep_all_total
from food_ml.models import load_run_model
from food_ml.preprocessing import WEIGHT_SCALE_G, Nutrition5kDataset

N_FOLDS = 5
N_REPEATS = 10
SHRINK_K = 10  # shrink: 皿数がこの数のとき、材料別の値と共通の1本をちょうど半々にする
BLEND_GRID = np.round(np.arange(0.0, 1.01, 0.1), 1)

TTA_NAMES = ["none", "flip4"]


# ---------- 判定ラインの選び方 ----------

def best_threshold(score: np.ndarray, true: np.ndarray) -> float:
    return float(max(THRESHOLD_GRID, key=lambda t: _f1(score >= t, true)))


def decide_thresholds(method: str, score: np.ndarray, true: np.ndarray) -> np.ndarray:
    """score, true: 判定ラインを決める側の皿 [皿, 材料]。戻り値: 材料ごとの判定ライン [材料]"""
    n_ing = score.shape[1]
    if method == "fixed_0.5":
        return np.full(n_ing, 0.5)
    g = best_threshold(score, true)
    if method == "global":
        return np.full(n_ing, g)
    th = np.full(n_ing, g)
    for j in range(n_ing):
        n_pos = int(true[:, j].sum())
        if n_pos == 0:
            continue
        own = best_threshold(score[:, j], true[:, j])
        if method == "per_ing_5" and n_pos >= 5:
            th[j] = own
        elif method == "per_ing_15" and n_pos >= 15:
            th[j] = own
        elif method == "shrink_10":
            th[j] = (n_pos * own + SHRINK_K * g) / (n_pos + SHRINK_K)
    return th


THRESHOLD_METHODS = ["fixed_0.5", "global", "per_ing_5", "per_ing_15", "shrink_10"]


# ---------- 材料ごとの重さ ----------

def weight_candidates(pred: dict, base_mean, base_median, train_total_mean) -> dict:
    """後処理の候補ごとの「材料ごとの重さ」[皿, 材料]（blend以外）"""
    n = pred["score"].shape[0]
    scale = (keep_all_total(pred) / train_total_mean)[:, None]  # keep_all の総重量で皿の大きさを見る
    return {
        "model": pred["weight_g"],
        "mean": np.tile(base_mean, (n, 1)),
        "median": np.tile(base_median, (n, 1)),
        "median_scaled": base_median[None, :] * scale,
    }


def weight_mae(w: np.ndarray, pred: dict, rows) -> float:
    true = pred["present"][rows] > 0.5
    return float(np.abs(w[rows] - pred["true_weight_g"][rows])[true].mean())


def weight_bias(w: np.ndarray, pred: dict) -> float:
    """答えが平均して何g重め(+)・軽め(-)か（実際にのっている材料について）"""
    true = pred["present"] > 0.5
    return float((w - pred["true_weight_g"])[true].mean())


# ---------- 交差検証 ----------

def cross_validate(pred: dict, base_mean, base_median, train_total_mean, seed: int) -> dict:
    """1回分: valを5つに分け、4つで決めて1つで採点、を5回。採点した答えを全皿分つなげて成績を出す。"""
    true = pred["present"] > 0.5
    n = true.shape[0]
    folds = np.array_split(np.random.default_rng(seed).permutation(n), N_FOLDS)
    passed = {m: np.zeros_like(true) for m in THRESHOLD_METHODS}
    cands = weight_candidates(pred, base_mean, base_median, train_total_mean)
    blend_w = np.zeros_like(pred["weight_g"])
    alphas = []
    for k in range(N_FOLDS):
        held = folds[k]
        tune = np.concatenate([folds[i] for i in range(N_FOLDS) if i != k])
        for m in THRESHOLD_METHODS:
            th = decide_thresholds(m, pred["score"][tune], true[tune])
            passed[m][held] = pred["score"][held] >= th
        # blend: 混ぜる割合 a を4つ側で決める（a=1 ならモデルそのまま、a=0 なら median_scaled）
        a = min(BLEND_GRID, key=lambda a: weight_mae(
            a * cands["model"] + (1 - a) * cands["median_scaled"], pred, tune))
        alphas.append(float(a))
        blend_w[held] = (a * cands["model"] + (1 - a) * cands["median_scaled"])[held]

    res = {}
    for m in THRESHOLD_METHODS:
        p = passed[m]
        per_ing = [_f1(p[:, j], true[:, j]) for j in range(true.shape[1]) if true[:, j].any()]
        res[f"f1_micro/{m}"] = _f1(p, true)
        res[f"f1_macro/{m}"] = float(np.mean(per_ing))
    all_rows = np.arange(n)
    for name, w in {**cands, "blend": blend_w}.items():
        res[f"weight_mae/{name}"] = weight_mae(w, pred, all_rows)
    res["blend_alpha"] = float(np.mean(alphas))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="train.py の保存先（例: artifacts/runs/r50_v1）")
    args = ap.parse_args()

    run = Path(args.run)
    cfg = json.loads((run / "run_config.json").read_text(encoding="utf-8"))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    val_ds = Nutrition5kDataset(cfg["processed"], cfg["images"], "val")
    # 手抜き版の重さは、モデルが学習に使った皿（train、--add-unused なら unused も）から作る
    train_splits = ("train", "unused") if cfg.get("add_unused") else "train"
    train_ds = Nutrition5kDataset(cfg["processed"], cfg["images"], train_splits, min_total_g=5.0)
    w_train = train_ds.weight.numpy() * WEIGHT_SCALE_G
    present_train = train_ds.present.numpy() > 0.5
    base_mean = np.array([w_train[present_train[:, j], j].mean() for j in range(w_train.shape[1])])
    base_median = np.array([np.median(w_train[present_train[:, j], j]) for j in range(w_train.shape[1])])
    train_total_mean = float((w_train.sum(1) + train_ds.other.numpy()[:, 0] * WEIGHT_SCALE_G).mean())

    model, _ = load_run_model(run)  # アンサンブルの run でもよい
    model.to(device)
    loader = DataLoader(val_ds, batch_size=32, num_workers=4)

    report = {"run": str(run), "split": "val", "dishes": len(val_ds), "weight_mode": cfg.get("weight_mode", "marginal"),
              "folds": N_FOLDS, "repeats": N_REPEATS, "results": {}}
    weight_mode = cfg.get("weight_mode", "marginal")
    for tta in TTA_NAMES:
        pred = collect_predictions(model, loader, device, tta, weight_mode)
        runs = [cross_validate(pred, base_mean, base_median, train_total_mean, seed) for seed in range(N_REPEATS)]
        summary = {k: {"mean": float(np.mean([r[k] for r in runs])), "std": float(np.std([r[k] for r in runs]))}
                   for k in runs[0]}
        true_total = pred["true_weight_g"].sum(1) + pred["true_other_g"]
        summary["total_mae_g_keep_all"] = float(np.abs(keep_all_total(pred) - true_total).mean())
        cands = weight_candidates(pred, base_mean, base_median, train_total_mean)
        summary["weight_bias_g"] = {name: weight_bias(w, pred) for name, w in cands.items()}
        report["results"][tta] = summary

    (run / "postprocess_val.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"val {len(val_ds)}皿を{N_FOLDS}つに分けて交差検証（分け方を変えて{N_REPEATS}回の平均 ± ぶれ）")
    print("\n[B] 判定ラインの選び方   F1（全体）           F1（材料平均）")
    for tta in TTA_NAMES:
        r = report["results"][tta]
        print(f"  TTA={tta}")
        for m in THRESHOLD_METHODS:
            a, b = r[f"f1_micro/{m}"], r[f"f1_macro/{m}"]
            print(f"    {m:14s} {a['mean']:.3f} ± {a['std']:.3f}    {b['mean']:.3f} ± {b['std']:.3f}")
    print("\n[C] 材料ごとの重さの誤差 g（実際にのっている材料）   ※偏り = 平均して何g重め(+)/軽め(-)か")
    for tta in TTA_NAMES:
        r = report["results"][tta]
        print(f"  TTA={tta}")
        for name in ["model", "mean", "median", "median_scaled", "blend"]:
            mae = r[f"weight_mae/{name}"]["mean"]
            bias = r["weight_bias_g"].get(name)
            extra = f"   偏り {bias:+.1f}g" if bias is not None else f"   （混ぜる割合 model {r['blend_alpha']['mean']:.2f}）"
            print(f"    {name:14s} {mae:6.1f}{extra}")
    print("\n総重量の誤差 g（keep_all）: " +
          ", ".join(f"TTA={t} {report['results'][t]['total_mae_g_keep_all']:.1f}" for t in TTA_NAMES))
    print(f"保存: {run / 'postprocess_val.json'}")


if __name__ == "__main__":
    main()

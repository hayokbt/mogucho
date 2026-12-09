"""担当B: 評価のための部品（予測の収集・材料別閾値の決定・指標の計算・ベースライン）。

- 材料別の判定閾値は val だけで決める。公式testは、決めた閾値で最後に1回だけ測る。
- 指標: 材料分類 Precision / Recall / F1、材料重量MAE、総重量MAE。
- 総重量の出し方を2通り比べる:
    threshold : 閾値を超えた材料の重さ + その他の重さ（閾値未満の材料の重さは捨てる）
    keep_all  : 閾値未満の材料の重さを「その他の重さ」に入れる。総重量 = 全材料の重さ + その他
  どちらも「総重量 = 出力する材料の重さ合計 + その他の重さ」は守れる。
- GT_Mensa_2025での外部評価は別途（調理状態・粒度の合う食品だけ比較し、対応率・除外理由を記録）。
"""
import numpy as np
import torch

from food_ml.preprocessing import WEIGHT_SCALE_G

THRESHOLD_GRID = np.round(np.arange(0.05, 0.96, 0.05), 2)
MIN_POSITIVES_FOR_OWN_THRESHOLD = 5  # valでこの皿数未満しか出ない材料は、全体共通の閾値を使う


@torch.inference_mode()
def collect_predictions(model, loader, device) -> dict:
    """loader の全皿についてモデルの答えと正解を集める（重さはgに戻す）。"""
    model.eval()
    out = {k: [] for k in ["score", "weight_g", "other_g", "present", "true_weight_g", "true_other_g"]}
    for images, present, weight, other in loader:
        logits, pred_w, pred_o = model(images.to(device))
        out["score"].append(torch.sigmoid(logits).cpu())
        out["weight_g"].append(pred_w.cpu() * WEIGHT_SCALE_G)
        out["other_g"].append(pred_o.squeeze(1).cpu() * WEIGHT_SCALE_G)
        out["present"].append(present)
        out["true_weight_g"].append(weight * WEIGHT_SCALE_G)
        out["true_other_g"].append(other.squeeze(1) * WEIGHT_SCALE_G)
    return {k: torch.cat(v).numpy().astype(np.float64) for k, v in out.items()}


def _f1(pred: np.ndarray, true: np.ndarray) -> float:
    tp = (pred & true).sum()
    return 2 * tp / max(2 * tp + (pred & ~true).sum() + (~pred & true).sum(), 1)


def tune_thresholds(score: np.ndarray, present: np.ndarray) -> tuple[np.ndarray, float]:
    """材料ごとに、F1が一番高くなる閾値を選ぶ（valで使う）。

    valにほとんど出てこない材料は、全体でF1が一番高い共通の閾値を使う（少ない皿に合わせすぎないため）。
    戻り値: (材料ごとの閾値 [N], 共通の閾値)
    """
    true = present > 0.5
    global_th = max(THRESHOLD_GRID, key=lambda t: _f1(score >= t, true))
    thresholds = np.full(score.shape[1], global_th)
    for j in range(score.shape[1]):
        if true[:, j].sum() >= MIN_POSITIVES_FOR_OWN_THRESHOLD:
            thresholds[j] = max(THRESHOLD_GRID, key=lambda t: _f1(score[:, j] >= t, true[:, j]))
    return thresholds, float(global_th)


def compute_metrics(pred: dict, thresholds: np.ndarray) -> dict:
    """決めた閾値で、材料分類・材料重量・総重量の成績を計算する。"""
    true = pred["present"] > 0.5
    passed = pred["score"] >= thresholds
    tp, fp, fn = (passed & true).sum(), (passed & ~true).sum(), (~passed & true).sum()
    true_total = pred["true_weight_g"].sum(1) + pred["true_other_g"]
    total_threshold = (pred["weight_g"] * passed).sum(1) + pred["other_g"]
    total_keep_all = pred["weight_g"].sum(1) + pred["other_g"]
    per_ing_f1 = [_f1(passed[:, j], true[:, j]) for j in range(true.shape[1]) if true[:, j].any()]
    return {
        "dishes": int(true.shape[0]),
        "precision": float(tp / max(tp + fp, 1)),
        "recall": float(tp / max(tp + fn, 1)),
        "f1_micro": float(2 * tp / max(2 * tp + fp + fn, 1)),
        "f1_macro": float(np.mean(per_ing_f1)),
        # 実際にのっている材料について、重さの誤差(g)
        "weight_mae_g": float(np.abs(pred["weight_g"] - pred["true_weight_g"])[true].mean()),
        "total_mae_g_threshold": float(np.abs(total_threshold - true_total).mean()),
        "total_mae_g_keep_all": float(np.abs(total_keep_all - true_total).mean()),
        "true_total_mean_g": float(true_total.mean()),
    }


def per_ingredient_table(pred: dict, thresholds: np.ndarray, ingredient_ids: list[str]) -> list[dict]:
    """材料ごとの閾値・出現皿数・F1・重量MAE（csvに保存して見る用）。"""
    true = pred["present"] > 0.5
    passed = pred["score"] >= thresholds
    rows = []
    for j, ing in enumerate(ingredient_ids):
        t = true[:, j]
        rows.append({
            "ingredient_id": ing, "threshold": float(thresholds[j]), "dishes": int(t.sum()),
            "f1": round(_f1(passed[:, j], t), 3) if t.any() else None,
            "weight_mae_g": round(float(np.abs(pred["weight_g"][t, j] - pred["true_weight_g"][t, j]).mean()), 1)
            if t.any() else None,
        })
    return rows


def baseline_predictions(train_ds, target: dict) -> dict:
    """写真を見ない「手抜き版」の答え。trainの正解だけから作る。

    - スコア: その材料がtrainで出てくる割合（どの皿にも同じ値）
    - 重さ: その材料がのっているときの、trainでの平均の重さ
    - その他: trainでの平均
    """
    present = train_ds.present.numpy().astype(np.float64)
    weight_g = train_ds.weight.numpy().astype(np.float64) * WEIGHT_SCALE_G
    freq = present.mean(0)
    mean_when_present = weight_g.sum(0) / np.maximum(present.sum(0), 1)
    n = target["present"].shape[0]
    return {
        "score": np.tile(freq, (n, 1)),
        "weight_g": np.tile(mean_when_present, (n, 1)),
        "other_g": np.full(n, train_ds.other.numpy().mean() * WEIGHT_SCALE_G),
        "present": target["present"], "true_weight_g": target["true_weight_g"],
        "true_other_g": target["true_other_g"],
    }

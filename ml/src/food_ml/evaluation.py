"""担当B: 評価のための部品（予測の収集・材料別閾値の決定・指標の計算・ベースライン）。

- 材料別の判定閾値は val だけで決める。公式testは、決めた閾値で最後に1回だけ測る。
- 指標: 材料分類 Precision / Recall / F1、材料重量MAE、総重量MAE。
- 総重量の出し方を2通り比べる:
    threshold : 閾値を超えた材料の重さ + その他の重さ（閾値未満の材料の重さは捨てる）
    keep_all  : 閾値未満の材料の重さを「その他の重さ」に入れる。総重量 = 全材料の重さ + その他
  どちらも「総重量 = 出力する材料の重さ合計 + その他の重さ」は守れる。
- v1.1.0 からの後処理（どれも val だけで決める。比べた結果は scripts/compare_postprocess.py）:
    TTA       : 写真を上下左右に反転した4枚の答えを平均する（flip4）
    判定ライン: 材料別の値と全材料共通の1本の間をとる（shrink）。valの皿数が少ない材料ほど共通の1本に近づける
    重さの補正: モデルの重さは軽めに出るので、「手抜き版の真ん中の重さ × 皿の大きさ」と混ぜる（blend）
- GT_Mensa_2025での外部評価は別途（調理状態・粒度の合う食品だけ比較し、対応率・除外理由を記録）。
"""
import numpy as np
import torch

from food_ml.models import expected_weights, predict_with_tta
from food_ml.preprocessing import WEIGHT_SCALE_G

THRESHOLD_GRID = np.round(np.arange(0.05, 0.96, 0.05), 2)
MIN_POSITIVES_FOR_OWN_THRESHOLD = 5  # per_ing: valでこの皿数未満しか出ない材料は、全体共通の閾値を使う
SHRINK_K = 10  # shrink: valの皿数がこの数のとき、材料別の値と共通の1本をちょうど半々にする
THRESHOLD_METHODS = ["per_ing", "shrink"]
BLEND_GRID = np.round(np.arange(0.0, 1.01, 0.05), 2)


@torch.inference_mode()
def collect_predictions(model, loader, device, tta: str = "none", weight_mode: str = "marginal") -> dict:
    """loader の全皿についてモデルの答えと正解を集める（重さはgに戻す）。tta="flip4" で反転4枚の平均。

    weight_g   : 材料ごとの重さ（出力する材料の重さに使う）
    expected_g : 総重量の計算に使う重さの見込み（marginal では weight_g と同じ、conditional では スコア×重さ）
    """
    model.eval()
    out = {k: [] for k in ["score", "weight_g", "expected_g", "other_g", "present", "true_weight_g",
                           "true_other_g"]}
    for images, present, weight, other in loader:
        score, pred_w, pred_o = predict_with_tta(model, images.to(device), tta)
        out["expected_g"].append(expected_weights(score, pred_w, weight_mode).cpu() * WEIGHT_SCALE_G)
        out["score"].append(score.cpu())
        out["weight_g"].append(pred_w.cpu() * WEIGHT_SCALE_G)
        out["other_g"].append(pred_o.squeeze(1).cpu() * WEIGHT_SCALE_G)
        out["present"].append(present)
        out["true_weight_g"].append(weight * WEIGHT_SCALE_G)
        out["true_other_g"].append(other.squeeze(1) * WEIGHT_SCALE_G)
    return {k: torch.cat(v).numpy().astype(np.float64) for k, v in out.items()}


def _f1(pred: np.ndarray, true: np.ndarray) -> float:
    tp = (pred & true).sum()
    return 2 * tp / max(2 * tp + (pred & ~true).sum() + (~pred & true).sum(), 1)


def tune_thresholds(score: np.ndarray, present: np.ndarray, method: str = "shrink") -> tuple[np.ndarray, float]:
    """材料ごとの判定ラインを決める（valで使う）。

    method="per_ing": 材料ごとにF1が一番高い値（v1.0.0）。valに5皿未満の材料は共通の1本
    method="shrink" : 材料ごとの値と共通の1本を、valの皿数で重み付けして平均する
                      判定ライン = (皿数 × 材料ごとの値 + SHRINK_K × 共通の1本) / (皿数 + SHRINK_K)
                      皿数が少ない材料ほど共通の1本に近づき、少ない皿に合わせすぎない
    戻り値: (材料ごとの閾値 [N], 共通の閾値)
    """
    if method not in THRESHOLD_METHODS:
        raise ValueError(f"未対応の決め方です: {method}（使えるもの: {THRESHOLD_METHODS}）")
    true = present > 0.5
    global_th = float(max(THRESHOLD_GRID, key=lambda t: _f1(score >= t, true)))
    thresholds = np.full(score.shape[1], global_th)
    for j in range(score.shape[1]):
        n_pos = int(true[:, j].sum())
        if n_pos == 0:
            continue
        own = float(max(THRESHOLD_GRID, key=lambda t: _f1(score[:, j] >= t, true[:, j])))
        if method == "per_ing" and n_pos >= MIN_POSITIVES_FOR_OWN_THRESHOLD:
            thresholds[j] = own
        elif method == "shrink":
            thresholds[j] = (n_pos * own + SHRINK_K * global_th) / (n_pos + SHRINK_K)
    return np.round(thresholds, 4), global_th


# ---------- 材料ごとの重さの補正（blend） ----------

def train_weight_stats(train_ds) -> dict:
    """trainの正解から、補正に使う数字を作る。
    median_g        : 材料ごとの「のっているときの重さ」の真ん中の値(g)
    total_mean_g    : 1皿の総重量の平均(g)
    """
    w = train_ds.weight.numpy().astype(np.float64) * WEIGHT_SCALE_G
    present = train_ds.present.numpy() > 0.5
    median = np.array([np.median(w[present[:, j], j]) if present[:, j].any() else 0.0
                       for j in range(w.shape[1])])
    total = w.sum(1) + train_ds.other.numpy()[:, 0].astype(np.float64) * WEIGHT_SCALE_G
    return {"median_g": median, "total_mean_g": float(total.mean())}


def keep_all_total(pred: dict) -> np.ndarray:
    """モデルの総重量 [皿]（keep_all）= 全材料の重さの見込み + その他。重さの補正の前の値で計算する。"""
    return pred.get("expected_g", pred["weight_g"]).sum(1) + pred["other_g"]


def blend_weights(weight_g: np.ndarray, total: np.ndarray, alpha: float, median_g: np.ndarray,
                  total_mean_g: float) -> np.ndarray:
    """材料ごとの重さ = alpha × モデルの重さ + (1 - alpha) × 真ん中の重さ × (モデルの総重量 / trainの平均総重量)

    weight_g [皿, 材料], total [皿]（keep_all_total）。alpha=1 ならモデルそのまま。
    皿が大きければ真ん中の重さも大きくする。
    """
    scaled_median = median_g[None, :] * (total / total_mean_g)[:, None]
    return alpha * weight_g + (1 - alpha) * scaled_median


def tune_blend(pred: dict, stats: dict) -> float:
    """実際にのっている材料の重さの誤差が一番小さくなる alpha を選ぶ（valで使う）。"""
    true = pred["present"] > 0.5

    def mae(a):
        w = blend_weights(pred["weight_g"], keep_all_total(pred), a, stats["median_g"], stats["total_mean_g"])
        return np.abs(w - pred["true_weight_g"])[true].mean()
    return float(min(BLEND_GRID, key=mae))


def apply_postprocess(pred: dict, alpha: float, stats: dict) -> dict:
    """pred の材料ごとの重さを補正したもの（元の重さは weight_g_raw に残す）。"""
    out = dict(pred)
    out["weight_g_raw"] = pred["weight_g"]
    out["weight_g"] = blend_weights(pred["weight_g"], keep_all_total(pred), alpha, stats["median_g"],
                                    stats["total_mean_g"])
    return out


def compute_metrics(pred: dict, thresholds: np.ndarray) -> dict:
    """決めた閾値で、材料分類・材料重量・総重量の成績を計算する。"""
    true = pred["present"] > 0.5
    passed = pred["score"] >= thresholds
    tp, fp, fn = (passed & true).sum(), (passed & ~true).sum(), (~passed & true).sum()
    true_total = pred["true_weight_g"].sum(1) + pred["true_other_g"]
    # 総重量はモデルのそのままの重さで計算する（重さの補正は、出力する材料ごとの重さにだけ使う）
    raw_w = pred.get("weight_g_raw", pred["weight_g"])
    total_threshold = (raw_w * passed).sum(1) + pred["other_g"]
    total_keep_all = keep_all_total(pred)
    # predict と同じ出し方: 総重量は keep_all。ただし補正後の出力材料の合計がそれを超えたら、その合計
    total_predict = np.maximum(total_keep_all, (pred["weight_g"] * passed).sum(1))
    per_ing_f1 = [_f1(passed[:, j], true[:, j]) for j in range(true.shape[1]) if true[:, j].any()]
    return {
        "dishes": int(true.shape[0]),
        "precision": float(tp / max(tp + fp, 1)),
        "recall": float(tp / max(tp + fn, 1)),
        "f1_micro": float(2 * tp / max(2 * tp + fp + fn, 1)),
        "f1_macro": float(np.mean(per_ing_f1)),
        # 実際にのっている材料について、重さの誤差(g)
        "weight_mae_g": float(np.abs(pred["weight_g"] - pred["true_weight_g"])[true].mean()),
        "weight_rmse_g": float(np.sqrt(((pred["weight_g"] - pred["true_weight_g"])[true] ** 2).mean())),
        # 誤検出（のっていないのに「ある」と出力した材料）の重さ = 余計に足された重さ(g)。正解は0g
        "false_positive_weight_mean_g": float(pred["weight_g"][passed & ~true].mean()) if (passed & ~true).any()
        else 0.0,
        "total_mae_g_threshold": float(np.abs(total_threshold - true_total).mean()),
        "total_mae_g_keep_all": float(np.abs(total_keep_all - true_total).mean()),
        "total_mae_g_predict": float(np.abs(total_predict - true_total).mean()),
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

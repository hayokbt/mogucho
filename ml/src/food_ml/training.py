"""担当B: 学習のための部品（損失の計算・1エポック分の学習・valでの採点）。

- データ拡張は preprocessing.build_transform(train=True) にある。
- 検証(val)は②でtrainから分けた259皿を使い、早期終了とモデル選択に使う。
- 公式testとGT_Mensa_2025は、学習・閾値調整・モデル選択に使わない。
"""
import torch
from torch.nn import functional as F

from food_ml.models import expected_weights
from food_ml.preprocessing import WEIGHT_SCALE_G

# 重さの損失（Huber / SmoothL1）の切り替え点。100g単位なので 0.1 = 10g。
# 誤差10g未満は2乗、10g以上は誤差の大きさに比例。大きく外れた皿に引っぱられすぎないようにする。
HUBER_BETA = 0.1


def compute_loss(outputs, present, weight, other, total_weight: float = 0.0, weight_mode: str = "marginal"):
    """1バッチ分の損失。どれも「1皿あたりの合計」を皿の数で平均する。

    weight_mode="marginal"   : 55材料すべての重さを採点する（のっていない材料の正解は0g）。v1.0.0
    weight_mode="conditional": 実際にのっている材料の重さだけを採点する（「もしのっていたら何gか」を学ぶ）。
                               0g の正解に引っぱられて、のっている材料の重さが軽めに出るのを防ぐ
    total_weight > 0 のとき、総重量のずれも採点に入れる。足し方は predict の総重量（keep_all）と同じ:
      marginal: 全材料の重さ＋その他 / conditional: Σ(存在スコア × 重さ)＋その他
      conditional の総重量の採点では、存在スコアは動かさない（detach）。存在の判定が総重量に振り回されないため。
    戻り値: (合計の損失, {"presence": .., "weight": .., "other": .., "total": ..})
    """
    logits, pred_weight, pred_other = outputs
    loss_presence = F.binary_cross_entropy_with_logits(logits, present, reduction="none").sum(1).mean()
    weight_err = F.smooth_l1_loss(pred_weight, weight, beta=HUBER_BETA, reduction="none")
    if weight_mode == "conditional":
        weight_err = weight_err * present  # のっていない材料の重さは採点しない
    # marginal では、のっていない材料は正解0gなので、「0gと答える」ことも学習される
    loss_weight = weight_err.sum(1).mean()
    loss_other = F.smooth_l1_loss(pred_other, other, beta=HUBER_BETA, reduction="none").sum(1).mean()
    score = torch.sigmoid(logits).detach()
    pred_total = expected_weights(score, pred_weight, weight_mode).sum(1) + pred_other.squeeze(1)
    true_total = weight.sum(1) + other.squeeze(1)
    loss_total = F.smooth_l1_loss(pred_total, true_total, beta=HUBER_BETA)
    loss = loss_presence + loss_weight + loss_other + total_weight * loss_total
    return loss, {"presence": loss_presence.item(), "weight": loss_weight.item(),
                  "other": loss_other.item(), "total": loss_total.item()}


def train_one_epoch(model, loader, optimizer, device, scaler=None, total_weight: float = 0.0,
                    weight_mode: str = "marginal"):
    """trainの皿を1周する（1エポック）。採点して、重みを少し直す、をバッチごとにくり返す。"""
    model.train()
    sums, n = {"loss": 0.0, "presence": 0.0, "weight": 0.0, "other": 0.0, "total": 0.0}, 0
    for images, present, weight, other in loader:
        images, present = images.to(device, non_blocking=True), present.to(device)
        weight, other = weight.to(device), other.to(device)

        optimizer.zero_grad(set_to_none=True)
        # GPUでは半精度(float16)で計算して速くする（autocast）。CPUではふつうに計算する。
        with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=scaler is not None):
            outputs = model(images)
        loss, parts = compute_loss([o.float() for o in outputs], present, weight, other, total_weight,
                                   weight_mode)
        if scaler is not None:
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            optimizer.step()

        b = images.size(0)
        sums["loss"] += loss.item() * b
        for k, v in parts.items():
            sums[k] += v * b
        n += b
    return {k: v / n for k, v in sums.items()}


@torch.inference_mode()
def evaluate(model, loader, device, threshold: float = 0.5, total_weight: float = 0.0,
             weight_mode: str = "marginal"):
    """valの皿で採点だけする（重みは直さない）。

    返す値: 損失と、仮の判定ライン(threshold)での目安の成績
      f1           : 材料があるかの当たり具合（0〜1、1が満点）。全材料まとめて計算
      total_mae_g  : 総重量の平均誤差(g)。総重量 = 判定ラインを超えた材料の重さ + その他
      total_mae_g_keep_all : 総重量 = 全材料の重さ + その他 のときの平均誤差(g)
                             （conditional では 全材料の 存在スコア×重さ + その他）
    材料ごとの判定ラインは、学習が終わったあと evaluation で決める。
    """
    model.eval()
    sums, n = {"loss": 0.0, "presence": 0.0, "weight": 0.0, "other": 0.0, "total": 0.0}, 0
    tp = fp = fn = 0.0
    total_abs_err = keep_all_abs_err = 0.0
    for images, present, weight, other in loader:
        images, present = images.to(device, non_blocking=True), present.to(device)
        weight, other = weight.to(device), other.to(device)
        outputs = model(images)
        loss, parts = compute_loss(outputs, present, weight, other, total_weight, weight_mode)

        logits, pred_weight, pred_other = outputs
        pred_present = (torch.sigmoid(logits) >= threshold).float()
        tp += (pred_present * present).sum().item()
        fp += (pred_present * (1 - present)).sum().item()
        fn += ((1 - pred_present) * present).sum().item()
        pred_total = (pred_weight * pred_present).sum(1) + pred_other.squeeze(1)
        true_total = weight.sum(1) + other.squeeze(1)
        total_abs_err += (pred_total - true_total).abs().sum().item() * WEIGHT_SCALE_G
        keep_all_total = (expected_weights(torch.sigmoid(logits), pred_weight, weight_mode).sum(1)
                          + pred_other.squeeze(1))
        keep_all_abs_err += (keep_all_total - true_total).abs().sum().item() * WEIGHT_SCALE_G

        b = images.size(0)
        sums["loss"] += loss.item() * b
        for k, v in parts.items():
            sums[k] += v * b
        n += b
    result = {k: v / n for k, v in sums.items()}
    result["f1"] = 2 * tp / max(2 * tp + fp + fn, 1.0)
    result["total_mae_g"] = total_abs_err / n
    result["total_mae_g_keep_all"] = keep_all_abs_err / n
    return result

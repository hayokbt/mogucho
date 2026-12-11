"""学習したモデルを、C・Aに渡すモデル一式（同じ版の3ファイル）に書き出す。

使い方（ml フォルダで。先に evaluate.py で val の閾値を決めておく）:
  uv run scripts/export_model.py --run artifacts/runs/r50_v1 --version 1.1.0

出力（Git対象外）: artifacts/export/ingredient_model/v<版>/
  model_weights.pth      … best.pth の重み（state_dict）
  model_config.json      … モデル構造・版・画像サイズ・正規化・材料別閾値・重量の単位・成績
  ingredient_labels.json … 出力の番号 → 材料ID
このフォルダをまるごと C・A に渡し、server-side/models/ingredient_model/v<版>/ に置いてもらう。
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import torch

from food_ml.models import ensemble_architectures, load_run_model
from food_ml.preprocessing import IMAGE_SIZE, IMAGENET_MEAN, IMAGENET_STD, WEIGHT_SCALE_G


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="train.py の保存先（例: artifacts/runs/r18_v4）")
    ap.add_argument("--version", required=True, help="モデルの版（例: 1.0.0）")
    ap.add_argument("--out", default="artifacts/export/ingredient_model")
    args = ap.parse_args()

    run = Path(args.run)
    cfg = json.loads((run / "run_config.json").read_text(encoding="utf-8"))
    th = json.loads((run / "thresholds.json").read_text(encoding="utf-8"))
    labels_src = json.loads((Path(cfg["processed"]) / "ingredient_labels.json").read_text(encoding="utf-8"))
    out = Path(args.out) / f"v{args.version}"
    out.mkdir(parents=True, exist_ok=True)

    # 1. 重み（CPUの float32 にそろえて保存）
    #    アンサンブルなら、中のモデルの重みをまとめて1ファイルに入れる（キーが members.0. … になる）
    state = load_run_model(run)[0].state_dict()
    torch.save({k: v.float() if v.is_floating_point() else v for k, v in state.items()},
               out / "model_weights.pth")

    # 2. ラベル（出力の番号 → 材料ID）
    keep = ["index", "ingredient_id", "name_en", "source_dataset", "source_ingredient_id"]
    ingredients = [{k: r[k] for k in keep} for r in sorted(labels_src["ingredients"], key=lambda r: int(r["index"]))]
    if len(ingredients) != cfg["num_ingredients"]:
        raise SystemExit("ラベル数とモデルの出力数が一致しません")
    (out / "ingredient_labels.json").write_text(json.dumps(
        {"label_version": labels_src["label_version"], "ingredients": ingredients},
        ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. 設定
    reports = {}
    for split in ["val", "test"]:
        p = run / f"report_{split}.json"
        if p.exists():
            r = json.loads(p.read_text(encoding="utf-8"))["model"]
            reports[split] = {k: round(v, 4) for k, v in r.items()}
    config = {
        "model_version": args.version,
        "architecture": cfg["architecture"],
        "ensemble_architectures": ensemble_architectures(cfg),  # アンサンブルでなければ null
        "num_ingredients": cfg["num_ingredients"],
        "label_version": labels_src["label_version"],
        "input": {
            "color": "RGB",
            "size_hw": list(IMAGE_SIZE),
            "resize": "縦長の画像は90度回して横長にし、縦横比を保たず size_hw に縮める（切り抜きなし）",
            "normalize_mean": IMAGENET_MEAN,
            "normalize_std": IMAGENET_STD,
        },
        "outputs": {
            "presence": "logit → Sigmoid で存在スコア(0〜1)",
            "weights": "材料別重量。Softplus 済み。× weight_scale_g で g。weight_mode が conditional なら"
                       "「その材料がのっていたら何gか」、marginal なら「この皿でのその材料の重さ」",
            "other": "対象外材料の重量。Softplus 済み。× weight_scale_g で g",
        },
        "weight_scale_g": WEIGHT_SCALE_G,
        "weight_mode": cfg.get("weight_mode", "marginal"),
        "thresholds": th["thresholds"],
        "thresholds_decided_on": th["decided_on"],
        "postprocess": th.get("postprocess", {"tta": "none", "threshold_method": "per_ing", "weight_blend": None}),
        "postprocess_note": {
            "tta": "none: そのまま1回 / flip4: そのまま・左右・上下・上下左右の4枚の答え（Sigmoid後のスコア・重さ）を平均",
            "weight_blend": "出力する材料の重さ = alpha × モデルの重さ + (1 - alpha) × median_g × (keep_allの総重量 / total_mean_g)",
        },
        "total_weight_rule": "keep_all: 総重量 = 全材料の重さ(補正前。conditional では 存在スコア×重さ) + その他。unidentified = 総重量 - 出力材料の重さ(補正後)"
                             "。マイナスなら0にして、総重量 = 出力材料の重さ",
        "training": {"run": run.name, "train_dishes": cfg["train_dishes"], "val_dishes": cfg["val_dishes"],
                     "options": {k: cfg.get(k) for k in ["total_loss", "aug", "add_unused", "dropout", "seed",
                                                         "weight_mode", "side_frames", "side_prob"]},
                     "ensemble_members": cfg.get("members")},  # アンサンブルの中の run とその設定
        "metrics": reports,
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (out / "model_config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

    size_mb = (out / "model_weights.pth").stat().st_size / 1e6
    print(f"書き出し: {out}  （重み {size_mb:.1f}MB、材料 {len(ingredients)}種、成績 {list(reports) or 'なし'}）")


if __name__ == "__main__":
    main()

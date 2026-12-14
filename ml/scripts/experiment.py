"""学習 → 交差検証 → 評価 → 書き出し を1回でまとめて実行し、最後に成績を1表にする。

使い方（ml フォルダで。--name 以外の train.py の設定はそのまま後ろに並べる）:
  uv run scripts/experiment.py --name r50_v4 --arch resnet50 --total-loss 1 --aug strong --add-unused --weight-mode conditional --side-frames data/nutrition5k/side_frames --side-prob 0.25
学習済みの run を平均するアンサンブルを作って評価する（学習はしない）:
  uv run scripts/experiment.py --name ens_v2v3 --ensemble r50_v2 r50_v3
すでに学習が終わっている run の成績だけを並べて見る:
  uv run scripts/experiment.py --summary r50_v2 r50_v3 r50_v4

書き出しの版は 1.1.0-<name>（確認用。C・Aには渡さない）。testは使わない。
GT_Mensa は要件定義で「最終評価専用（モデル選択に使わない）」なので、ここでは評価しない。
版を決めたあとで scripts/evaluate_gt_mensa.py を1回だけ実行する。
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

RUNS = Path("artifacts/runs")
EXPORT = Path("artifacts/export/ingredient_model")


def run(script: str, *args: str):
    print(f"\n===== {script} {' '.join(args)}", flush=True)
    subprocess.run([sys.executable, f"scripts/{script}", *args], check=True)


def summary_row(name: str) -> dict:
    run_dir = RUNS / name
    row = {"run": name}
    post = run_dir / "postprocess_val.json"
    if post.exists():
        r = json.loads(post.read_text(encoding="utf-8"))["results"]["flip4"]
        row["val_F1"] = r["f1_micro/shrink_10"]["mean"]
        row["val_F1材料平均"] = r["f1_macro/shrink_10"]["mean"]
        row["val_重さg"] = r["weight_mae/blend"]["mean"]
        row["val_総重量g"] = r["total_mae_g_keep_all"]
    return row


def print_summary(names: list[str]):
    rows = [summary_row(n) for n in names]
    keys = ["run", "val_F1", "val_F1材料平均", "val_重さg", "val_総重量g"]
    print("\n（val の交差検証・flip4・shrink_10・blend。版はこの表だけで決める）")
    print("  ".join(f"{k:>12s}" for k in keys))
    for r in rows:
        cells = []
        for k in keys:
            v = r.get(k)
            cells.append(f"{v:>12s}" if isinstance(v, str) else (f"{v:12.3f}" if v is not None and v < 1.5
                                                                  else f"{v:12.1f}" if v is not None else f"{'-':>12s}"))
        print("  ".join(cells))


def make_ensemble(name: str, members: list[str]):
    """artifacts/runs/<name>/run_config.json だけを作る（重みは中の run の best.pth を使う）。"""
    cfgs = [json.loads((RUNS / m / "run_config.json").read_text(encoding="utf-8")) for m in members]
    for key in ["num_ingredients", "weight_mode", "processed", "images"]:
        if len({json.dumps(c.get(key)) for c in cfgs}) != 1:
            raise SystemExit(f"{key} がそろっていない run は平均できません: {[c.get(key) for c in cfgs]}")
    base = cfgs[0]
    cfg = {
        "name": name, "architecture": "ensemble", "ensemble": [(RUNS / m).as_posix() for m in members],
        "num_ingredients": base["num_ingredients"], "weight_mode": base.get("weight_mode", "marginal"),
        "processed": base["processed"], "images": base["images"], "image_size": base["image_size"],
        "weight_scale_g": base["weight_scale_g"],
        # 重さの補正に使う皿: どれか1つでも unused を使っていれば unused も含める
        "add_unused": any(c.get("add_unused") for c in cfgs),
        "train_dishes": max(c["train_dishes"] for c in cfgs), "val_dishes": base["val_dishes"],
        "members": {m: {k: c.get(k) for k in ["architecture", "total_loss", "aug", "add_unused", "side_frames",
                                               "side_prob", "seed"]} for m, c in zip(members, cfgs)},
    }
    (RUNS / name).mkdir(parents=True, exist_ok=True)
    (RUNS / name / "run_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"アンサンブル {name}: {members}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", help="この学習の名前")
    ap.add_argument("--summary", nargs="+", help="成績を並べるだけ（run の名前を並べる）")
    ap.add_argument("--ensemble", nargs="+", help="学習せず、これらの run の平均（アンサンブル）を作って評価する")
    args, train_args = ap.parse_known_args()
    if args.summary:
        print_summary(args.summary)
        return
    if not args.name:
        raise SystemExit("--name を指定してください")

    if args.ensemble:
        make_ensemble(args.name, args.ensemble)
    else:
        run("train.py", "--name", args.name, *train_args)
    run("compare_postprocess.py", "--run", str(RUNS / args.name))
    run("evaluate.py", "--run", str(RUNS / args.name))
    run("export_model.py", "--run", str(RUNS / args.name), "--version", f"1.1.0-{args.name}")
    print_summary([args.name])


if __name__ == "__main__":
    main()

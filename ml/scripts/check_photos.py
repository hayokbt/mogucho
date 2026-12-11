"""確認用の料理写真（自分で撮ったもの・data/web_photos など）で、書き出したモデルを比べる（Nutrition5k とは撮り方が違う写真への強さを見る）。

使い方（ml フォルダで）:
  uv run scripts/check_photos.py --model-dir artifacts/export/ingredient_model/v1.1.0-ens_r3e3e3b artifacts/export/ingredient_model/v1.1.0-ph_v1

写真と正解は data/test_photos/ に置く（data は Git に入らない）。正解は data/test_photos/labels.csv に書く:
  file,ingredients,total_g,note
  pasta.png,broccoli|bacon,,カルボナーラ。パスタは55材料にないので書かない
  - ingredients: 写真に見えていて、55材料（labels/ingredients_v1.csv）にあるものを | で区切って書く
                 写真からはどちらとも言えないものは / でつなぐ（例 chicken/chicken_thighs）。どちらを答えても当たり
  - total_g    : はかりで量った料理だけの重さ（皿は除く）。量っていなければ空のまま
  材料IDの一覧は、このスクリプトを --list-ids を付けて実行すると表示される。

出すもの（モデルごと）:
  見つけた割合（recall）  : 正解の材料のうち、モデルが「ある」と答えたもの
  当たりの割合（precision）: モデルが「ある」と答えた材料のうち、正解に書いてあったもの
  総重量の誤差            : total_g を書いた写真だけ
写真が数十枚しかないので、数字のぶれは大きい。大きな差（0.1 以上など）だけを信じること。
この写真は学習・閾値調整には使わない。v1.2 以降の版を選ぶときの参考に使う。
"""
import argparse
import csv
from pathlib import Path

from PIL import Image, ImageOps

from food_ml.inference import IngredientPredictor


def read_labels(photo_dir: Path, ids: list[str]) -> list[dict]:
    rows = []
    with open(photo_dir / "labels.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            # 材料ごとに「当たりとみなすIDの組」。/ でつないだものは、どれを答えても当たり
            truth = [frozenset(a.strip() for a in g.split("/") if a.strip())
                     for g in (r.get("ingredients") or "").split("|") if g.strip()]
            unknown = set().union(*truth) - set(ids) if truth else set()
            if unknown:
                raise SystemExit(f"{r['file']}: 55材料にないIDがあります: {sorted(unknown)}（--list-ids で一覧）")
            total = (r.get("total_g") or "").strip()
            rows.append({"file": r["file"], "truth": truth, "total_g": float(total) if total else None})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", nargs="+", required=True, help="比べる書き出し一式（いくつでも）")
    ap.add_argument("--photos", default="data/test_photos", help="写真と labels.csv のあるフォルダ")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--list-ids", action="store_true", help="55材料のIDを表示して終わる")
    ap.add_argument("--quiet", action="store_true", help="写真ごとの結果を出さない")
    args = ap.parse_args()

    photo_dir = Path(args.photos)
    summary = []
    for model_dir in args.model_dir:
        p = IngredientPredictor(model_dir, device="cpu" if args.cpu else None)
        if args.list_ids:
            print(" ".join(p.ingredient_ids))
            return
        rows = read_labels(photo_dir, p.ingredient_ids)
        print(f"\n===== {p.model_version}（写真 {len(rows)}枚）")
        n_truth = n_found = n_pred = n_ok = 0
        total_err = []
        for r in rows:
            with Image.open(photo_dir / r["file"]) as img:
                img = ImageOps.exif_transpose(img)  # スマホ写真の向き情報を反映する
                result = p.predict(img.convert("RGB"))
            pred = {i["ingredient_id"] for i in result["ingredients"]}
            allowed = set().union(*r["truth"]) if r["truth"] else set()
            found = [g for g in r["truth"] if g & pred]
            n_truth += len(r["truth"])
            n_found += len(found)
            n_pred += len(pred)
            n_ok += len(pred & allowed)
            if r["total_g"] is not None:
                total_err.append(result["estimated_total_weight_g"] - r["total_g"])
            if not args.quiet:
                hit = sorted(pred & allowed)
                missed = sorted("/".join(sorted(g)) for g in r["truth"] if not g & pred)
                extra = sorted(pred - allowed)
                print(f"  {r['file']}: 当たり {hit} / 見逃し {missed} / 余計 {extra}"
                      f" / 総重量 {result['estimated_total_weight_g']:.0f}g"
                      + (f"（正解 {r['total_g']:.0f}g）" if r["total_g"] is not None else ""))
        row = {"version": p.model_version, "recall": n_found / max(n_truth, 1),
               "precision": n_ok / max(n_pred, 1), "n_pred": n_pred,
               "total_mae": sum(abs(e) for e in total_err) / len(total_err) if total_err else None,
               "total_bias": sum(total_err) / len(total_err) if total_err else None, "n_total": len(total_err)}
        summary.append(row)

    print("\n（確認用の写真。枚数が少ないので大きな差だけを見る）")
    print(f"{'版':>24s}  {'見つけた割合':>8s}  {'当たりの割合':>8s}  {'答えた数':>6s}  {'総重量の誤差g':>10s}")
    for s in summary:
        tot = f"{s['total_mae']:.0f}（偏り{s['total_bias']:+.0f}, {s['n_total']}枚）" if s["total_mae"] is not None else "-"
        print(f"{s['version']:>24s}  {s['recall']:12.2f}  {s['precision']:12.2f}  {s['n_pred']:8d}  {tot:>10s}")


if __name__ == "__main__":
    main()

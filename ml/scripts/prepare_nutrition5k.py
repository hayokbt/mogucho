"""Nutrition5k を学習用に整理する（②データの整理）。

やること:
  1. 対象材料を決める（train で 50 皿以上に出て、1皿あたりの重さの中央値が 5 g 以上を材料とする）
  2. 材料ごとにIDを振る
  3. 1行 = 1皿 の正解表（教師ベクトル）を作る: 対象材料ごとの重さ(g)、その他の重さ(g)、総重量(g)
  4. 公式 train から約1割を検証用(val)に切り出す。増分スキャン（同じ皿に材料を足しながら
     撮ったもの）は「グループ」にまとめ、グループ単位で分けるので train と val に混ざらない
  5. 総重量が極端な皿と、test と同じ増分スキャンのグループにいる皿を train/val から外す

使い方（ml フォルダで）:
  uv run scripts/prepare_nutrition5k.py
出力:
  data/processed/nutrition5k_v1/dishes.csv            1行=1皿の正解表（Git対象外）
  data/processed/nutrition5k_v1/ingredient_labels.json 出力の順番 → 材料ID（Git対象外）
  labels/ingredients_v1.csv                           対象材料の一覧（Gitで共有、Cの対応表づくり用）
同じデータ・同じ設定なら、何回実行しても同じ結果になります（乱数の種を固定）。
"""
import argparse
import csv
import json
import random
import re
import statistics
from collections import defaultdict
from pathlib import Path

LABEL_VERSION = "v1"


def read_dish_metadata(path):
    """1行 = 1皿。先頭6列が皿の合計、その後は材料ごとに7列ずつ並ぶ（列数は皿ごとに違う）。"""
    dishes = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.reader(f):
            if not r:
                continue
            ings = [
                {"source_id": r[i], "name": r[i + 1], "grams": float(r[i + 2])}
                for i in range(6, len(r) - 6, 7)
            ]
            dishes[r[0]] = {"total_g": float(r[2]), "ingredients": ings}
    return dishes


def slug(name):
    """'spinach (raw)' -> 'spinach_raw'"""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def timestamp(dish_id):
    return int(dish_id.split("_")[1])


def make_groups(dish_ids, dishes, max_gap_s):
    """撮影時刻が近く（max_gap_s 秒以内）、材料が前の皿の部分集合/上位集合なら同じ皿の増分スキャンとみなす。"""
    groups, cur, prev = [], [], None
    for d in sorted(dish_ids, key=timestamp):
        s = {x["source_id"] for x in dishes[d]["ingredients"]}
        if prev is not None:
            ps = {x["source_id"] for x in dishes[prev]["ingredients"]}
            if timestamp(d) - timestamp(prev) <= max_gap_s and (s <= ps or ps <= s):
                cur.append(d)
                prev = d
                continue
            groups.append(cur)
        cur, prev = [d], d
    if cur:
        groups.append(cur)
    return {d: f"g{k:04d}" for k, g in enumerate(groups) for d in g}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/nutrition5k", help="Nutrition5k の保存先")
    ap.add_argument("--out", default="data/processed/nutrition5k_v1", help="正解表の出力先")
    ap.add_argument("--labels-out", default="labels/ingredients_v1.csv", help="材料一覧（Git共有用）")
    ap.add_argument("--min-dishes", type=int, default=50, help="対象材料: train で何皿以上に出るか")
    ap.add_argument("--min-median-g", type=float, default=5.0, help="対象材料: 1皿あたり重さの中央値(g)の下限")
    ap.add_argument("--val-ratio", type=float, default=0.10, help="train から検証用に切り出す割合")
    ap.add_argument("--min-total-g", type=float, default=5.0, help="これ未満の皿は train/val から外す")
    ap.add_argument("--max-total-g", type=float, default=1500.0, help="これを超える皿は train/val から外す")
    ap.add_argument("--group-gap-s", type=int, default=600, help="増分スキャンとみなす撮影間隔(秒)")
    ap.add_argument("--keep-test-overlap", action="store_true",
                    help="test と同じ増分スキャンのグループにいる train の皿を外さずに残す")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    d = Path(args.data)

    # --- 読み込み ---
    dishes = {}
    for name in ["dish_metadata_cafe1.csv", "dish_metadata_cafe2.csv"]:
        dishes.update(read_dish_metadata(d / "metadata" / name))
    img_dir = d / "imagery" / "realsense_overhead"
    have_img = {p.parent.name for p in img_dir.glob("*/rgb.png")}
    ids = sorted(have_img & dishes.keys())
    train_ids = set((d / "dish_ids/splits/rgb_train_ids.txt").read_text().split())
    test_ids = set((d / "dish_ids/splits/rgb_test_ids.txt").read_text().split())
    print(f"画像とメタデータが揃う皿: {len(ids)}")

    # --- 5. 極端な皿の判定（公式 test は触らない） ---
    split, note = {}, {}
    for x in ids:
        t = dishes[x]["total_g"]
        if x in test_ids:
            split[x] = "test"
        elif x not in train_ids:
            split[x] = "unused"
            note[x] = "公式分割の外（Cafe2）"
        elif t < args.min_total_g or t > args.max_total_g:
            split[x] = "excluded"
            note[x] = f"総重量 {t:g}g（{args.min_total_g:g}g未満 / {args.max_total_g:g}g超）"
        else:
            split[x] = "train"

    # --- 4. 検証用の切り出し（増分スキャンのグループ単位） ---
    group = make_groups(ids, dishes, args.group_gap_s)
    members = defaultdict(list)
    for x in ids:
        members[group[x]].append(x)
    # 公式の分け方でも、同じ皿の増分スキャンが train と test にまたがっていることがある。
    # test の成績が甘くならないよう、test と同じグループにいる train の皿は外す（test はそのまま）
    if not args.keep_test_overlap:
        for g, ms in members.items():
            if any(split[m] == "test" for m in ms):
                for m in ms:
                    if split[m] == "train":
                        split[m] = "excluded"
                        note[m] = f"test と同じ増分スキャンのグループ（{g}）"
    # グループ全員が train のものだけを val 候補にする
    cand = sorted(g for g, ms in members.items() if all(split[m] == "train" for m in ms))
    n_train = sum(1 for x in ids if split[x] == "train")
    rng = random.Random(args.seed)
    rng.shuffle(cand)
    n_val = 0
    for g in cand:
        if n_val >= args.val_ratio * n_train:
            break
        for m in members[g]:
            split[m] = "val"
        n_val += len(members[g])
    # 漏れの確認: 同じグループが train と val にまたがっていないか
    for g, ms in members.items():
        assert not ({"train", "val"} <= {split[m] for m in ms}), f"{g} が train と val にまたがっています"

    # --- 1・2. 対象材料の決定とIDの付与（val を切り出した後の train だけで数える。val・test を見ないため） ---
    grams, names = defaultdict(list), {}
    for x in ids:
        if split[x] != "train":
            continue
        for ing in dishes[x]["ingredients"]:
            grams[ing["source_id"]].append(ing["grams"])
            names[ing["source_id"]] = ing["name"]
    chosen = [
        s for s in grams
        if len(grams[s]) >= args.min_dishes and statistics.median(grams[s]) >= args.min_median_g
    ]
    total_train_g = sum(sum(v) for v in grams.values())
    chosen.sort(key=lambda s: (-sum(grams[s]), s))  # 重量の多い順（同じなら元ID順）
    labels = [
        {
            "index": k,
            "ingredient_id": slug(names[s]),
            "name_en": names[s],
            "source_dataset": "nutrition5k",
            "source_ingredient_id": s,
            "train_dishes": len(grams[s]),
            "median_g": round(statistics.median(grams[s]), 1),
        }
        for k, s in enumerate(chosen)
    ]
    assert len({l["ingredient_id"] for l in labels}) == len(labels), "材料IDが重複しました"
    cover = sum(sum(grams[s]) for s in chosen) / total_train_g
    print(f"対象材料: {len(labels)} 種（train の全重量の {cover:.0%} をカバー）")

    # --- 3. 正解表（1行 = 1皿） ---
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    idx = {s: k for k, s in enumerate(chosen)}
    header = ["dish_id", "split", "group_id", "total_g", "other_g"] + [f"{l['ingredient_id']}_g" for l in labels] + ["note"]
    with open(out / "dishes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for x in ids:
            vec = [0.0] * len(labels)
            other = 0.0
            for ing in dishes[x]["ingredients"]:
                if ing["source_id"] in idx:
                    vec[idx[ing["source_id"]]] += ing["grams"]
                else:
                    other += ing["grams"]
            w.writerow([x, split[x], group[x], f"{dishes[x]['total_g']:g}", f"{other:.2f}"]
                       + [f"{v:.2f}" for v in vec] + [note.get(x, "")])

    with open(out / "ingredient_labels.json", "w", encoding="utf-8") as f:
        json.dump({"label_version": LABEL_VERSION, "settings": vars(args), "ingredients": labels},
                  f, ensure_ascii=False, indent=2)

    lab = Path(args.labels_out)
    lab.parent.mkdir(parents=True, exist_ok=True)
    with open(lab, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(labels[0].keys()))
        w.writeheader()
        w.writerows(labels)

    # --- 結果の表示 ---
    count = defaultdict(int)
    for x in ids:
        count[split[x]] += 1
    print("分け方: " + " / ".join(f"{k} {count[k]}" for k in ["train", "val", "test", "excluded", "unused"]))
    print(f"増分スキャンのグループ数: {len(members)}")
    n_overlap = sum(1 for x in ids if split[x] == "excluded" and note[x].startswith("test と同じ"))
    if n_overlap:
        print(f"  除外: test と同じグループの train の皿 {n_overlap}")
    for x in ids:
        if split[x] == "excluded" and not note[x].startswith("test と同じ"):
            print(f"  除外: {x} {note[x]}")
    print(f"出力: {out / 'dishes.csv'}, {out / 'ingredient_labels.json'}, {lab}")


if __name__ == "__main__":
    main()

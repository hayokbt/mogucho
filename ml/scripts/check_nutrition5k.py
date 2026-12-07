"""ダウンロードした Nutrition5k を簡単に点検する。

使い方（ml フォルダで）:
  uv run scripts/check_nutrition5k.py
結果は画面に表示し、材料の出現回数を data/nutrition5k/ingredient_counts.csv に保存します。
"""
import argparse
import csv
from collections import Counter
from pathlib import Path

from PIL import Image


def read_dish_metadata(path):
    """1行 = 1皿。先頭6列が皿の合計、その後は材料ごとに7列ずつ並ぶ（列数は皿ごとに違う）。"""
    dishes = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.reader(f):
            if not r:
                continue
            ings = [
                {"id": r[i], "name": r[i + 1], "grams": float(r[i + 2])}
                for i in range(6, len(r) - 6, 7)
            ]
            dishes[r[0]] = {"total_mass_g": float(r[2]), "ingredients": ings}
    return dishes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/nutrition5k")
    d = Path(ap.parse_args().data)

    dishes = {}
    for name in ["dish_metadata_cafe1.csv", "dish_metadata_cafe2.csv"]:
        dishes.update(read_dish_metadata(d / "metadata" / name))
    img_dir = d / "imagery" / "realsense_overhead"
    images = {p.parent.name: p for p in img_dir.glob("*/rgb.png")}
    train = set((d / "dish_ids/splits/rgb_train_ids.txt").read_text().split())
    test = set((d / "dish_ids/splits/rgb_test_ids.txt").read_text().split())

    print("=== 件数 ===")
    print(f"メタデータのある皿: {len(dishes)}")
    print(f"真上RGB画像: {len(images)}")
    usable = {k for k in images if k in dishes}
    print(f"画像とメタデータが両方ある皿: {len(usable)}")
    print(f"  公式train: {len(usable & train)} / 公式test: {len(usable & test)} / 分割なし(Cafe2): {len(usable - train - test)}")

    print("\n=== 欠損・異常 ===")
    broken = []
    for k in sorted(usable):
        try:
            with Image.open(images[k]) as im:
                im.verify()
        except Exception:
            broken.append(k)
    print(f"開けない画像: {len(broken)} {broken[:5]}")
    print(f"画像はあるがメタデータなし: {len(set(images) - set(dishes))}")
    no_ing = [k for k in usable if not dishes[k]["ingredients"]]
    print(f"材料が0個の皿: {len(no_ing)}")
    masses = sorted(dishes[k]["total_mass_g"] for k in usable)
    print(f"総重量(g): 最小 {masses[0]:.0f} / 中央 {masses[len(masses)//2]:.0f} / 最大 {masses[-1]:.0f}")
    print(f"総重量が5g未満の皿: {sum(m < 5 for m in masses)}  1500g超の皿: {sum(m > 1500 for m in masses)}")

    print("\n=== 材料の出現回数（画像のある皿） ===")
    cnt = Counter(i["name"] for k in usable for i in dishes[k]["ingredients"])
    print(f"材料の種類: {len(cnt)}")
    for t in [10, 30, 50, 100]:
        print(f"  {t}皿以上に出てくる材料: {sum(c >= t for c in cnt.values())} 種類")
    print("上位20:")
    for name, c in cnt.most_common(20):
        print(f"  {c:5d}  {name}")
    out_csv = d / "ingredient_counts.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ingredient", "dish_count"])
        w.writerows(cnt.most_common())
    print(f"\n材料の出現回数を保存: {out_csv}")


if __name__ == "__main__":
    main()

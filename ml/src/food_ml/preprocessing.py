"""担当B: 写真と正解（dishes.csv）を組にして、モデルに渡せる形にする。

- 写真の前処理（大きさをそろえる・色の数字をならす）は、学習とpredictで同じものを使う。
- 正解の重さは「100g単位」にして扱う（WEIGHT_SCALE_G）。predictで100倍してgに戻す。
- 正解はモデルの入力には入れず、採点（損失の計算）にだけ使う。
- 公式testとGT_Mensa_2025は、学習・閾値調整・モデル選択に使わない。
"""
import csv
import json
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision.transforms import v2

# 写真の大きさ（縦, 横）。元の写真は 480x640 なので、縦横比を変えずに 0.6倍にする。
# 切り抜き（crop）はしない。端の料理が消えると、重さの正解とずれるため。
IMAGE_SIZE = (288, 384)

# ImageNetで学習したときの色のならし方。学習済みResNetに合わせる。
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

# 重さの単位。学習中は g ÷ 100 で扱う（例: 180g → 1.8）。
WEIGHT_SCALE_G = 100.0


def build_transform(train: bool) -> v2.Compose:
    """写真 → モデルに入れる数字の並び（テンソル）。train=True のときだけ少し変化をつける。"""
    steps = [v2.ToImage(), v2.Resize(IMAGE_SIZE, antialias=True)]
    if train:
        # 真上から撮った写真なので、左右・上下を反転しても同じ料理・同じ重さ。
        # 毎回ちがう向きで見せて、向きを丸暗記しないようにする（データ拡張）。
        steps += [
            v2.RandomHorizontalFlip(),
            v2.RandomVerticalFlip(),
            v2.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.1),
        ]
    steps += [v2.ToDtype(torch.float32, scale=True), v2.Normalize(IMAGENET_MEAN, IMAGENET_STD)]
    return v2.Compose(steps)


def load_ingredient_ids(processed_dir: str | Path) -> list[str]:
    """ingredient_labels.json から、出力の順番どおりの材料IDリストを読む。"""
    data = json.loads((Path(processed_dir) / "ingredient_labels.json").read_text(encoding="utf-8"))
    rows = sorted(data["ingredients"], key=lambda r: int(r["index"]))
    return [r["ingredient_id"] for r in rows]


class Nutrition5kDataset(Dataset):
    """dishes.csv の1行（1皿）を、(写真, 正解) の組にして返す。

    返す値:
      image   : 写真のテンソル [3, 288, 384]
      present : 材料があるか 0/1 [55]          … スコアの正解
      weight  : 材料ごとの重さ（100g単位）[55]  … 重さの正解
      other   : その他の重さ（100g単位）[1]     … その他の正解
    """

    def __init__(self, processed_dir, image_dir, split: str, train: bool = False):
        self.image_dir = Path(image_dir)
        self.ingredient_ids = load_ingredient_ids(processed_dir)
        self.transform = build_transform(train)

        with open(Path(processed_dir) / "dishes.csv", encoding="utf-8", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["split"] == split]
        if not rows:
            raise ValueError(f"split={split!r} の皿が dishes.csv にありません")

        self.dish_ids = [r["dish_id"] for r in rows]
        # 正解は最初に全部テンソルにしておく（毎回CSVを読み直さない）
        grams = torch.tensor(
            [[float(r[f"{i}_g"]) for i in self.ingredient_ids] for r in rows], dtype=torch.float32
        )
        self.present = (grams > 0).float()
        self.weight = grams / WEIGHT_SCALE_G
        self.other = torch.tensor([[float(r["other_g"])] for r in rows]) / WEIGHT_SCALE_G

    def __len__(self) -> int:
        return len(self.dish_ids)

    def image_path(self, idx: int) -> Path:
        return self.image_dir / self.dish_ids[idx] / "rgb.png"

    def __getitem__(self, idx: int):
        with Image.open(self.image_path(idx)) as img:
            image = self.transform(img.convert("RGB"))
        return image, self.present[idx], self.weight[idx], self.other[idx]

"""担当B: 材料認識・重量推定のモデル（基本設計 p.6）。

構成: 共通のCNN特徴抽出部（ResNet18）→ 512個の特徴 → 3つの出力層
  - 材料分類   [B, N] : 材料ごとのlogit。Sigmoidで0〜1の存在スコアにする（学習はBCEWithLogitsLoss）
  - 材料別重量 [B, N] : 材料ごとの重さ（100g単位）。Softplusで0以上にする
  - その他重量 [B, 1] : 対象55種に入らない材料の重さの合計（100g単位）。Softplusで0以上にする
N は対象材料数（v1は55）、B は一度に入れる写真の枚数（バッチサイズ）。
総重量は別に予測しない。predictで「閾値を超えた材料の重さ＋その他の重さ」として計算する。
"""
import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import ResNet18_Weights, resnet18

"""担当B: 材料認識・重量推定のモデル（基本設計 p.6）。

構成: 共通のCNN特徴抽出部（ResNet18 / 34 / 50）→ 特徴（ResNet18・34は512個、50は2048個）→ 3つの出力層
  - 材料分類   [B, N] : 材料ごとのlogit。Sigmoidで0〜1の存在スコアにする（学習はBCEWithLogitsLoss）
  - 材料別重量 [B, N] : 材料ごとの重さ（100g単位）。Softplusで0以上にする
  - その他重量 [B, 1] : 対象55種に入らない材料の重さの合計（100g単位）。Softplusで0以上にする
N は対象材料数（v1は55）、B は一度に入れる写真の枚数（バッチサイズ）。
総重量は別に予測しない。predictで「閾値を超えた材料の重さ＋その他の重さ」として計算する。
"""
import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import (ResNet18_Weights, ResNet34_Weights, ResNet50_Weights, resnet18, resnet34,
                                resnet50)

# 使えるモデル構造と、ImageNetの学習済み重み
ARCHITECTURES = {
    "resnet18": (resnet18, ResNet18_Weights.IMAGENET1K_V1),
    "resnet34": (resnet34, ResNet34_Weights.IMAGENET1K_V1),
    "resnet50": (resnet50, ResNet50_Weights.IMAGENET1K_V2),
}


class IngredientModel(nn.Module):
    def __init__(self, num_ingredients: int, architecture: str = "resnet18", pretrained: bool = False,
                 dropout: float = 0.2):
        """pretrained=True: ImageNetの学習済み重みから始める（学習を始めるときだけ使う）。
        predictでは pretrained=False で形だけ作り、model_weights.pth を読み込む。
        """
        super().__init__()
        if architecture not in ARCHITECTURES:
            raise ValueError(f"未対応のモデル構造です: {architecture}（使えるもの: {list(ARCHITECTURES)}）")
        build, weights = ARCHITECTURES[architecture]
        backbone = build(weights=weights if pretrained else None)
        num_features = backbone.fc.in_features  # ResNet18・34 は 512、ResNet50 は 2048
        backbone.fc = nn.Identity()  # ImageNetの1000分類の出力層を外し、特徴をそのまま出す
        self.backbone = backbone

        self.dropout = nn.Dropout(dropout)  # 学習中だけ特徴の一部をランダムに0にして、丸暗記を防ぐ
        self.presence_head = nn.Linear(num_features, num_ingredients)
        self.weight_head = nn.Linear(num_features, num_ingredients)
        self.other_head = nn.Linear(num_features, 1)

    def forward(self, images: torch.Tensor):
        """images [B, 3, H, W] → (presence_logits [B, N], weights [B, N], other [B, 1])"""
        features = self.dropout(self.backbone(images))
        presence_logits = self.presence_head(features)
        weights = F.softplus(self.weight_head(features))
        other = F.softplus(self.other_head(features))
        return presence_logits, weights, other

    def head_parameters(self):
        """3つの出力層の重み。学習の最初は、ここだけを動かす。"""
        return [*self.presence_head.parameters(), *self.weight_head.parameters(),
                *self.other_head.parameters()]

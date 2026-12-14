"""担当B: 材料認識・重量推定のモデル（基本設計 p.6）。

構成: 共通のCNN特徴抽出部（ResNet18 / 34 / 50、ConvNeXt-Tiny、EfficientNetV2-S）
      → 特徴（ResNet18・34は512個、50は2048個、ConvNeXt-Tinyは768個、EfficientNetV2-Sは1280個）→ 3つの出力層
  - 材料分類   [B, N] : 材料ごとのlogit。Sigmoidで0〜1の存在スコアにする（学習はBCEWithLogitsLoss）
  - 材料別重量 [B, N] : 材料ごとの重さ（100g単位）。Softplusで0以上にする
  - その他重量 [B, 1] : 対象55種に入らない材料の重さの合計（100g単位）。Softplusで0以上にする
N は対象材料数（v1は55）、B は一度に入れる写真の枚数（バッチサイズ）。
総重量は別に予測しない。predictで「閾値を超えた材料の重さ＋その他の重さ」として計算する。
"""
import json
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import (ConvNeXt_Tiny_Weights, EfficientNet_V2_S_Weights, ResNet18_Weights, ResNet34_Weights,
                                ResNet50_Weights, convnext_tiny, efficientnet_v2_s, resnet18, resnet34, resnet50)

# 使えるモデル構造と、ImageNetの学習済み重み（すべて TorchVision に入っているもの）
ARCHITECTURES = {
    "resnet18": (resnet18, ResNet18_Weights.IMAGENET1K_V1),
    "resnet34": (resnet34, ResNet34_Weights.IMAGENET1K_V1),
    "resnet50": (resnet50, ResNet50_Weights.IMAGENET1K_V2),
    # ResNet より新しい構造。ImageNet の正解率は ResNet50 80.9% に対して 82.5% / 84.2%
    "convnext_tiny": (convnext_tiny, ConvNeXt_Tiny_Weights.IMAGENET1K_V1),
    "efficientnet_v2_s": (efficientnet_v2_s, EfficientNet_V2_S_Weights.IMAGENET1K_V1),
}


def _remove_imagenet_classifier(backbone: nn.Module) -> int:
    """ImageNetの1000分類の出力層を外して、特徴をそのまま出すようにする。戻り値は特徴の数。

    出力層の場所はモデル構造によって違う:
      ResNet         : fc（Linear）
      ConvNeXt       : classifier = [LayerNorm2d, Flatten, Linear] の最後の Linear だけ外す
      EfficientNetV2 : classifier = [Dropout, Linear] をまるごと外す（Dropout はこちらで別に持つ）
    """
    if hasattr(backbone, "fc"):
        num_features = backbone.fc.in_features
        backbone.fc = nn.Identity()
    elif isinstance(backbone.classifier[-1], nn.Linear) and isinstance(backbone.classifier[0], nn.Dropout):
        num_features = backbone.classifier[-1].in_features
        backbone.classifier = nn.Identity()
    else:
        num_features = backbone.classifier[-1].in_features
        backbone.classifier[-1] = nn.Identity()
    return num_features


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
        num_features = _remove_imagenet_classifier(backbone)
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


# 推論するときに写真を反転させて、答えを平均する（TTA: Test Time Augmentation）。
# 学習でも上下左右の反転を見せているので、どの向きでも同じ料理・同じ重さとして答えられる。
# 画像テンソルは [B, 3, 縦, 横] なので、次元 -1 が左右、-2 が上下の反転。
TTA_FLIPS = {
    "none": [()],                               # そのまま1回だけ
    "flip4": [(), (-1,), (-2,), (-2, -1)],     # そのまま・左右・上下・上下左右 の4回
}


@torch.inference_mode()
def predict_with_tta(model: nn.Module, images: torch.Tensor, tta: str = "none"):
    """反転した写真それぞれの答えを平均する。model は eval() にしておくこと。

    戻り値: (存在スコア [B, N] 0〜1, 材料別重量 [B, N], その他重量 [B, 1])  ※重さは100g単位
    存在スコアは Sigmoid のあとで平均する（logit ではなく確率を平均する）。
    """
    if tta not in TTA_FLIPS:
        raise ValueError(f"未対応のTTAです: {tta}（使えるもの: {list(TTA_FLIPS)}）")
    flips = TTA_FLIPS[tta]
    score = weights = other = 0
    for dims in flips:
        logits, w, o = model(torch.flip(images, dims) if dims else images)
        score = score + torch.sigmoid(logits)
        weights = weights + w
        other = other + o
    return score / len(flips), weights / len(flips), other / len(flips)


# 材料別重量の意味（学習のしかた）。run_config・model_config の weight_mode に記録する。
#   marginal    : v1.0.0。「この皿でのその材料の重さ」。のっていない材料は 0 と学習する
#   conditional : v1.1.0〜。「もしのっていたら何gか」。のっている材料だけで重さを採点する
#                 皿全体への寄与（総重量の計算に使う）は 存在スコア × 重さ
WEIGHT_MODES = ["marginal", "conditional"]


def expected_weights(score: torch.Tensor, weights: torch.Tensor, weight_mode: str) -> torch.Tensor:
    """総重量の計算に使う、材料ごとの重さの見込み [B, N]。score は 0〜1 の存在スコア。"""
    if weight_mode == "marginal":
        return weights
    if weight_mode == "conditional":
        return score * weights
    raise ValueError(f"未対応の weight_mode です: {weight_mode}（使えるもの: {WEIGHT_MODES}）")


class EnsembleModel(nn.Module):
    """いくつかの学習済みモデルの答えを平均する（アンサンブル）。

    1つのモデルだけだと、学習のたびの「たまたま」で成績が揺れる。平均すると、その揺れが打ち消し合う。
    存在スコアは確率（Sigmoid のあと）で平均し、IngredientModel と同じ形（logit）に戻して返すので、
    評価・predict の残りの処理はそのまま使える。重さ・その他の重さはそのまま平均する。
    """

    def __init__(self, members: list[nn.Module]):
        super().__init__()
        self.members = nn.ModuleList(members)

    def forward(self, images: torch.Tensor):
        outs = [m(images) for m in self.members]
        prob = torch.stack([torch.sigmoid(o[0]) for o in outs]).mean(0)
        logits = torch.logit(prob.clamp(1e-6, 1 - 1e-6))
        weights = torch.stack([o[1] for o in outs]).mean(0)
        other = torch.stack([o[2] for o in outs]).mean(0)
        return logits, weights, other


def build_model(num_ingredients: int, architecture: str, ensemble_architectures: list[str] | None = None) -> nn.Module:
    """形だけ作る（重みは読み込まない）。ensemble_architectures があればアンサンブル。"""
    if ensemble_architectures:
        return EnsembleModel([IngredientModel(num_ingredients, architecture=a) for a in ensemble_architectures])
    return IngredientModel(num_ingredients, architecture=architecture)


def load_run_model(run_dir: str | Path) -> tuple[nn.Module, dict]:
    """artifacts/runs/<name> から学習済みモデルを読み込む。アンサンブルの run なら、中の run をそれぞれ読む。
    戻り値: (モデル, run_config)
    """
    run_dir = Path(run_dir)
    cfg = json.loads((run_dir / "run_config.json").read_text(encoding="utf-8"))
    if cfg.get("ensemble"):
        return EnsembleModel([load_run_model(p)[0] for p in cfg["ensemble"]]), cfg
    model = IngredientModel(cfg["num_ingredients"], architecture=cfg["architecture"], pretrained=False)
    model.load_state_dict(torch.load(run_dir / "best.pth", map_location="cpu", weights_only=True))
    return model, cfg


def ensemble_architectures(cfg: dict) -> list[str] | None:
    """run_config から、アンサンブルの中のモデル構造の並び（アンサンブルでなければ None）"""
    if not cfg.get("ensemble"):
        return None
    return [json.loads((Path(p) / "run_config.json").read_text(encoding="utf-8"))["architecture"]
            for p in cfg["ensemble"]]

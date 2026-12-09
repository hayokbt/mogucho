# 担当B: 機械学習の作業メモ

担当者名: 未設定（役割記号B）

## 実装場所

`ml/src/food_ml/`の`preprocessing.py`・`models.py`・`training.py`・`inference.py`・`contracts.py`・`evaluation.py`が作業場所です。データは`ml/data/`、学習結果・書き出したモデルは`ml/artifacts/`（Git対象外）に置きます。手順は[ml/README](../../ml/README.md)。

## 詳細設計の記入欄

- Nutrition5kの取得版・RGB有効件数・分割照合: 済（2026-12-07）。真上RGB 3490皿（欠損0）、公式分割 train 2755 / test 507 / 分割外228（Cafe2）。詳細は[出典台帳](../data-sources.md)
- 対象材料一覧・安定ID・出現頻度・教師ベクトル: 済（2026-12-08）。55種（valを除くtrainで50皿以上・重さ中央値5g以上、train総重量の81%）。IDは英語名ベース（例: spinach_raw）、一覧は ml/labels/ingredients_v1.csv（Cと材料IDの形を要確認）。教師は1皿ごとに材料55種の重さ(g)＋その他の重さ(g)、存在(0/1)は重さ>0から作る。train 2316 / val 259 / test 507。増分スキャンをグループにまとめ、valとの混在とtestとの重複を防いだ。整理スクリプトは ml/scripts/prepare_nutrition5k.py
- CNN・事前学習重み・画像サイズ・正規化・拡張: 済（2026-12-09）。ResNet50（TorchVision、ImageNet学習済み IMAGENET1K_V2）＋出力層3つ（材料logit・材料別重量・その他重量）。画像は縦288×横384に縮小（切り抜き・拡大縮小なし、縦長は90度回転）、ImageNetの平均・標準偏差で正規化。学習時のみ上下左右反転・±20°回転・5%平行移動・色の変化
- 損失・重量変換・学習率・バッチ・エポック: 済（2026-12-09）。存在はBCEWithLogits、重量はSmoothL1（β=10g）、総重量（全材料＋その他）もSmoothL1で採点。重量は100g単位で学習しpredictで×100。出力層だけ3エポック→全体（ResNet部分は学習率1e-4、出力層1e-3、AdamW、cosine）、バッチ32、valの損失が5回改善しなければ早期終了（v1.0.0は13エポック目を採用）。trainにunused（Cafe2）227皿を追加し計2543皿
- 材料別閾値・低信頼・未知画像の扱い: 材料別閾値はvalでF1最大の値（0.05刻み、valで5皿未満の材料は共通値0.25）。閾値未満の材料の重さは`unidentified_weight_g`に含める（keep_all）。未知画像の判定は未実装
- 料理名分類の追加データ・範囲・null条件: v1.0.0では実装せず、常にnull
- CPU/CUDA・torch/torchvision・依存固定: torch 2.14.1 / torchvision 0.29.1 を全OSで固定（ml/uv.lock）。WindowsはCUDA 13.0版（学習PC: RTX 3060 12GB）、LinuxはCPU版、MacはPyPI版
- GT_Mensa_2025対応・除外・指標・ベースライン・合格値: 外部評価は未実施（12/19までに実施予定）。ベースラインは「写真を見ない手抜き版」（材料はtrainでの出現率、重さはtrainでの平均）

## C / Aへの成果物

- `predict(PIL.Image.Image) -> PredictionResult`、モデル定義、材料ID一覧。
- 同一版の重み・設定・ラベル、学習データなしでのCPU復元手順。
- 評価値、対応率、除外理由、推論時間、学習・外部データの出典。
- Cと食品成分表の対応・調理状態を確認する。栄養・価格計算・DBはCへ渡す。
- Aにも結合用モデル一式を共有する。

成果物・実験結果（Nutrition5k 公式test 507皿、1回のみ測定）:

| モデル版 | 対象材料数 | 内部F1 | 材料重量MAE | 総重量MAE | 外部対応率 | CPU推論時間 |
| --- | --- | --- | --- | --- | --- | --- |
| v1.0.0（ResNet50） | 55 | 0.573（P 0.536 / R 0.615） | 29.8g | 53.9g | 未実施 | 約64ms/枚（学習PCのCPU） |
| 手抜き版（ベースライン） | 55 | 0.140 | 28.7g | 121.5g | — | — |

- 材料重量MAEは、実際にのっている材料についての誤差。手抜き版と同程度で、改善の余地が大きい。
- 材料別閾値はvalに合わせすぎの傾向（testでは閾値0.5のほうがF1 0.591と高い）。次の版で見直す。
- valでの比較（ResNet18）: 総重量の採点を入れると総重量MAE 111g→69g。ResNet50で F1 0.557→0.667、総重量 71g→61g。

公式testと外部テストを学習・調整に流用しません。詳細は[モデル契約](../contracts/ml.md)と[出典台帳](../data-sources.md)へ。

# 担当B: 機械学習の作業メモ

担当者名: 未設定（役割記号B）

## 実装場所

`ml/src/food_ml/`の`preprocessing.py`・`models.py`・`training.py`・`inference.py`・`contracts.py`・`evaluation.py`が作業場所です。各ファイルに実装予定のコメントがあります。データは`ml/data/`、重み等は`ml/artifacts/`へ置きます。

## 詳細設計の記入欄

- Nutrition5kの取得版・RGB有効件数・分割照合: 済（2026-12-07）。真上RGB 3490皿（欠損0）、公式分割 train 2755 / test 507 / 分割外228（Cafe2）。詳細は[出典台帳](../data-sources.md)
- 対象材料一覧・安定ID・出現頻度・教師ベクトル: 済（2026-12-08）。55種（valを除くtrainで50皿以上・重さ中央値5g以上、train総重量の81%）。IDは英語名ベース（例: spinach_raw）、一覧は ml/labels/ingredients_v1.csv（Cと材料IDの形を要確認）。教師は1皿ごとに材料55種の重さ(g)＋その他の重さ(g)、存在(0/1)は重さ>0から作る。train 2316 / val 259 / test 507。増分スキャンをグループにまとめ、valとの混在とtestとの重複を防いだ。整理スクリプトは ml/scripts/prepare_nutrition5k.py
- CNN・事前学習重み・画像サイズ・正規化・拡張: 未決
- 損失・重量変換・学習率・バッチ・エポック: 未決
- 材料別閾値・低信頼・未知画像の扱い: 未決
- 料理名分類の追加データ・範囲・null条件: 未決
- CPU/CUDA・torch/torchvision・依存固定: torch 2.14.1 / torchvision 0.29.1 を全OSで固定（ml/uv.lock）。WindowsはCUDA 13.0版（学習PC: RTX 3060 12GB）、LinuxはCPU版、MacはPyPI版
- GT_Mensa_2025対応・除外・指標・ベースライン・合格値: 未決

## C / Aへの成果物

- `predict(PIL.Image.Image) -> PredictionResult`、モデル定義、材料ID一覧。
- 同一版の重み・設定・ラベル、学習データなしでのCPU復元手順。
- 評価値、対応率、除外理由、推論時間、学習・外部データの出典。
- Cと食品成分表の対応・調理状態を確認する。栄養・価格計算・DBはCへ渡す。
- Aにも結合用モデル一式を共有する。

成果物・実験結果の記入例（未実施）:

| モデル版 | 対象材料数 | 内部F1 | 材料重量MAE | 総重量MAE | 外部対応率 | CPU推論時間 |
| --- | --- | --- | --- | --- | --- | --- |
| 未提供 | — | — | — | — | — | — |

公式testと外部テストを学習・調整に流用しません。詳細は[モデル契約](../contracts/ml.md)と[出典台帳](../data-sources.md)へ。

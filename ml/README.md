# 機械学習（B）

学習・評価・推論のコードを置く場所です。`from food_ml import load_model, predict`で使えます（使い方は[モデル契約](../docs/contracts/ml.md)）。

| ファイル | 内容 |
| --- | --- |
| `preprocessing.py` | 画像の前処理（学習・推論で共通）、データ拡張（basic・strong・photo）、dishes.csvと写真を組にするDataset（横からの写真に置き換える設定あり） |
| `models.py` | ResNet（18/34/50）・EfficientNetV2-S・ConvNeXt-Tiny＋材料分類・材料別重量・その他重量の出力。いくつかのモデルの平均（アンサンブル）、反転した写真の答えの平均（TTA） |
| `training.py` | 損失（存在・重量・その他・総重量）、1エポックの学習、valでの採点 |
| `contracts.py` | Cに渡す推論結果の型 |
| `inference.py` | `load_model`・`predict(PIL.Image.Image) -> PredictionResult`（ダミーは`predict_dummy`） |
| `evaluation.py` | 材料別閾値の決定（per_ing・shrink）、重さの補正、Precision/Recall/F1・重量MAE/RMSE・総重量MAE、ベースライン |
| `tests/test_inference.py` | 復元・整合性テストの作業場所（未実装） |

Python 3.12を指定しています。torch 2.14.1 / torchvision 0.29.1を全OSで固定し、WindowsはCUDA 13.0版、LinuxはCPU版、MacはPyPI版を使います（`pyproject.toml`の`tool.uv.sources`）。

```bash
cd ml
uv sync --locked
uv run --locked python --version
```

## スクリプト（`ml/`で実行）

| コマンド | 内容 |
| --- | --- |
| `uv run --locked scripts/check_env.py` | torch・CUDA・GPUの確認 |
| `uv run --locked scripts/try_predict.py --model-dir <モデル一式> --image <画像> --cpu` | モデル一式からCPUで復元して1枚推論（`--dummy`でダミー） |
| `uv run --locked scripts/download_nutrition5k.py` | Nutrition5kの必要部分（真上RGB・メタデータ・分割、約1.45GB）を`data/nutrition5k/`へ取得。再実行で再開 |
| `uv run --locked scripts/check_nutrition5k.py` | 取得データの件数・欠損・材料頻度の点検 |
| `uv run --locked scripts/prepare_nutrition5k.py` | 学習用の正解表（`data/processed/nutrition5k_v1/`）と材料一覧の作成 |
| `uv run --locked scripts/check_dataset.py` / `check_model.py` | Dataset・モデルの動作確認 |
| `uv run --locked scripts/train.py --name <名前> [オプション]` | 学習。結果は`artifacts/runs/<名前>/` |
| `uv run --locked scripts/evaluate.py --run artifacts/runs/<名前>` | valで材料別閾値を決めて評価（testは`--split test --final`で最後に1回だけ） |
| `uv run --locked scripts/export_model.py --run artifacts/runs/<名前> --version <版>` | C・Aに渡す3ファイルを`artifacts/export/ingredient_model/v<版>/`に書き出す |
| `uv run --locked scripts/compare_postprocess.py --run artifacts/runs/<名前>` | valの交差検証（5分割×10回）で、判定ラインの決め方・重さの補正・TTAを比べる |
| `uv run --locked scripts/experiment.py --name <名前> [train.pyの設定]` | 学習→交差検証→評価→確認用の書き出しをまとめて実行。`--ensemble <run> <run> …`で平均、`--summary <run> …`で成績の一覧 |
| `uv run --locked scripts/download_side_frames.py` | Nutrition5kの側面動画から学習用の写真を切り出す（train・unusedの皿、DL約70GB、写真だけ残す） |
| `uv run --locked scripts/download_gt_mensa.py` / `evaluate_gt_mensa.py --model-dir <モデル一式>` | GT_Mensa_2025の取得と外部評価（版を決めた後に1回だけ） |
| `uv run --locked scripts/download_web_photos.py` / `check_photos.py --model-dir <モデル一式> …` | 確認用の料理写真（Wikimedia Commons）の取得と、撮り方の違う写真でのモデルの比較 |

v1.1.0の作り方（学習PC、`ml/`で。先に`download_side_frames.py`で側面の写真を用意する）:

```bash
uv run --locked scripts/experiment.py --name r50_v3 --arch resnet50 --total-loss 1 --aug strong --add-unused --weight-mode conditional --side-frames data/nutrition5k/side_frames
uv run --locked scripts/experiment.py --name ev2_v3 --arch efficientnet_v2_s --total-loss 1 --aug strong --add-unused --weight-mode conditional --side-frames data/nutrition5k/side_frames
uv run --locked scripts/experiment.py --name ev2_v3b --arch efficientnet_v2_s --total-loss 1 --aug strong --add-unused --weight-mode conditional --side-frames data/nutrition5k/side_frames --seed 43 --patience 8
uv run --locked scripts/experiment.py --name ens_r3e3e3b --ensemble r50_v3 ev2_v3 ev2_v3b
uv run --locked scripts/evaluate.py --run artifacts/runs/ens_r3e3e3b --tta none
uv run --locked scripts/evaluate.py --run artifacts/runs/ens_r3e3e3b --split test --final
uv run --locked scripts/export_model.py --run artifacts/runs/ens_r3e3e3b --version 1.1.0
```

v1.0.0の作り方（学習PC、`ml/`で）:

```bash
uv run --locked scripts/train.py --name r50_v1 --arch resnet50 --total-loss 1 --aug strong --add-unused
uv run --locked scripts/evaluate.py --run artifacts/runs/r50_v1
uv run --locked scripts/evaluate.py --run artifacts/runs/r50_v1 --split test --final
uv run --locked scripts/export_model.py --run artifacts/runs/r50_v1 --version 1.0.0
```

`data/`と`artifacts/`の中身はREADMEを除きGit対象外です。学習データは上のスクリプトを実行したときだけダウンロードします。

[Bの作業メモ](../docs/owners/B-ml.md) / [モデル受け渡し](../docs/contracts/ml.md)

# 機械学習（B）

学習・評価・推論のコードを置く場所です。`src/food_ml/`には、推論結果の型（`contracts.py`）と**ダミーの`predict`**（`inference.py`、写真を見ずに固定値を返す）があります。`from food_ml import predict`で使えます。学習済みモデル・実行可能な学習コマンドはまだありません。

| ファイル | 実装予定 |
| --- | --- |
| `preprocessing.py` | RGB・ラベル・材料ID・公式分割の照合と前処理 |
| `models.py` | 共通CNN・分類/重量/その他重量の出力 |
| `training.py` | 学習・検証・重み保存 |
| `contracts.py` | Cに渡す推論結果の型 |
| `inference.py` | `predict(PIL.Image.Image) -> PredictionResult` |
| `evaluation.py` | 内部評価・外部評価・対応率と除外理由 |
| `tests/test_inference.py` | 実モデル受領後の復元・整合性テストの作業場所 |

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
| `uv run --locked scripts/try_predict.py` | ダミー`predict`の出力形式の確認 |
| `uv run --locked scripts/download_nutrition5k.py` | Nutrition5kの必要部分（真上RGB・メタデータ・分割、約1.45GB）を`data/nutrition5k/`へ取得。再実行で再開 |
| `uv run --locked scripts/check_nutrition5k.py` | 取得データの件数・欠損・材料頻度の点検 |

サーバーからのインポート方法（パッケージ化）はB/Cで決めます。

`data/`と`artifacts/`の中身はREADMEを除きGit対象外です。学習データは上のスクリプトを実行したときだけダウンロードします。

[Bの作業メモ](../docs/owners/B-ml.md) / [モデル受け渡し](../docs/contracts/ml.md)

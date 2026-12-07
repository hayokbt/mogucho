# 機械学習（B）

学習・評価・推論のコードを置く場所です。`src/food_ml/`の各ファイルは、何を実装するかを記したコメントだけです。学習済みモデル・ダミー推論・実行可能な学習コマンドはまだありません。

| ファイル | 実装予定 |
| --- | --- |
| `preprocessing.py` | RGB・ラベル・材料ID・公式分割の照合と前処理 |
| `models.py` | 共通CNN・分類/重量/その他重量の出力 |
| `training.py` | 学習・検証・重み保存 |
| `contracts.py` | Cに渡す推論結果の型 |
| `inference.py` | `predict(PIL.Image.Image) -> PredictionResult` |
| `evaluation.py` | 内部評価・外部評価・対応率と除外理由 |
| `tests/test_inference.py` | 実モデル受領後の復元・整合性テストの作業場所 |

Python 3.12を初期指定しています。`pyproject.toml`と`uv.lock`は依存なしの作業用環境です。

```bash
cd ml
uv sync --locked
uv run --locked python --version
```

これはPython環境の復元だけで、PyTorch環境の完成を意味しません。BがCPU/CUDA、torch/torchvisionの対応版を決めてuvで依存を追加・ロックし、CのCPU推論環境と共有してください。機能追加時にパッケージ化とサーバーからのインポート方法もB/Cで決めます。

`data/`と`artifacts/`の中身はREADMEを除きGit対象外です。学習データの自動ダウンロードは行いません。

[Bの作業メモ](../docs/owners/B-ml.md) / [モデル受け渡し](../docs/contracts/ml.md)

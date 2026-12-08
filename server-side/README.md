# FastAPI・サーバー側（C）

役割分担v1.2に基づき、CはPythonサーバー全般を担当します。AndroidのRoom・DataStore・個人別基準・集計・予算・育成保存はAが実装します。CはAが算出した栄養目標・摂取量・予算をAPIで受け取り、推薦に利用します。

現時点は`app/main.py`から起動確認用の`GET /api/v1/health`のみを公開します。モデル・SQLiteは読み込まず、学習・推論・計算・マスター取込は行いません。

```bash
cd server-side
uv sync --locked
uv run --locked pytest
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

リポジトリ直下からの例です。このフォルダにいる場合は最初の`cd`は不要です。停止はCtrl+C。

| 場所 | 今後作るもの |
| --- | --- |
| `app/api/` | health・解析・推薦・料理詳細API |
| `app/schemas/` | Aと合わせるPydantic入出力・共通エラー |
| `app/services/` | Bの推論呼出し・栄養・価格・推薦 |
| `app/database/` | sqlite3接続・検索・9テーブルDDL |
| `app/config.py` | DB/モデルのパス・画像上限などの設定 |
| `scripts/` | DB初期化・食品Excel取込・料理の再計算 |
| `seed/` | 出典付き材料・価格・料理CSV |
| `data/` | `food_master.db`と取込元資料（生成・受領は今後） |
| `models/` | Bから受け取る重み・設定・ラベル一式 |
| `tests/` | 起動テスト。業務実装時に計算・DB・API検証を追加 |

TODOファイル・SQLはコメントのみです。実行しても機能やDBは生成しません。`uv.lock`は実際の依存解決結果です。Pythonは3.12系を初期指定しています。PyTorch等の学習・推論依存はBと環境を合わせてから追加します。

[全体README](../README.md) / [API契約](../docs/contracts/api.md) / [Cの作業メモ](../docs/owners/C-internal.md)

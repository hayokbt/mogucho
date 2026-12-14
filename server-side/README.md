# FastAPI・サーバー側（C）

C01（API・共通データ契約）とC02（SQLite・DB初期化）を実装済みです。Python 3.12・FastAPI・Pydantic v2・Python標準sqlite3を使います。AndroidやMLのコードは変更していません。

## 起動

リポジトリ直下から:

```bash
cd server-side
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

- 起動口: `app/main.py`。例外処理・OpenAPI・DB処理は別モジュールへ分離しています。
- health: <http://127.0.0.1:8000/api/v1/health>
- API文書: <http://127.0.0.1:8000/docs>
- 契約の型: `/openapi.json`の`components.schemas`。
- JSON例: [examples/contracts.json](examples/contracts.json)。すべて契約確認用の仮データで、実DBには投入しません。

公開するHTTPルートはhealthのみです。解析・推薦・料理詳細は型だけ実装し、実際のルート・推論・計算は後続タスクで接続します。未登録ルートは共通エラー`NOT_FOUND`の404を返します。

## DB初期化

`server-side/`内で実行します。

```bash
uv run --locked python scripts/init_db.py
```

`data/food_master.db`に9テーブルを新規作成します。初期seedは空なので、食品・価格・料理・モデルは生成しません。DDLと任意CSV seedの取込を1トランザクションで行い、失敗時はロールバックして今回のDBファイルも除去します。

別の場所へ作る場合:

```bash
uv run --locked python scripts/init_db.py --db data/master-review.db --seed-dir seed
```

既存DBは上書きしません。再生成が必要なら別の新規パスへ作成して確認します。`--db`・`--seed-dir`の相対パスは実行ディレクトリ基準です。CSV形式・依存順は[seed/README](seed/README.md)、制約は[app/database/schema.sql](app/database/schema.sql)にあります。SQLiteはSTRICTテーブルとJSON関数が利用できる版を使います（検証環境は3.45.1）。

| 環境変数 | 用途・既定値 |
| --- | --- |
| `MOGUCHO_DB_PATH` | DBパス。既定は`data/food_master.db`。相対値は`server-side/`基準 |
| `MOGUCHO_MODEL_DIR` | モデル配置先の予約設定。今回の実装ではモデルを読み込まない |

DB接続は既存ファイルだけを開き、既定では読取専用です。接続ごとに外部キーを有効化します。DB version 1・アプリ識別子・9テーブル・列定義・外部キーの整合性を検査します。利用者プロフィール・履歴・画像は保存しません。

## healthの状態

| status | model_loaded | database_ready | 意味 |
| --- | --- | --- | --- |
| `scaffold` | false | false | DBなし/未準備でもプロセスは起動している |
| `degraded` | false | true | DBスキーマを利用可能。モデルはまだ未接続 |
| `ok` | true | true | 型として定義済み。モデル統合後に使用する |

`database_ready`はDB構造の準備判定です。空の9テーブルでもtrueになり、食品・価格・料理やMLとの材料対応の準備完了を保証しません。マスターの業務上の検証はC03以降で追加します。モデル読込は今回行わないため、実際のhealthで`model_loaded`がtrueになることはありません。

## ファイル構成

| 場所 | 実装内容 |
| --- | --- |
| `app/schemas/` | 解析・推薦・料理・health・エラーのPydantic型、共通19栄養項目 |
| `app/error_handlers.py` | 入力検証・HTTP・業務例外・内部エラーの共通JSON化 |
| `app/openapi.py` | 未公開APIの型もOpenAPI componentsへ掲載 |
| `app/config.py` | DB/モデル配置先・画像上限10,000,000バイトの定義（画像受信はC08） |
| `app/database/connection.py` | 既存DBへの接続、トランザクション、準備判定 |
| `app/database/initialization.py` | 新規DB生成、SQL適用、CSV取込・失敗時の後始末 |
| `app/database/repositories.py` | 食品・材料・対応表・価格・料理の読取処理 |
| `scripts/init_db.py` | DB初期化CLI。実処理は`app/database/`へ委譲 |
| `examples/contracts.json` | 仮のJSON例。実データ・seedと区別する |
| `tests/` | 契約、共通エラー、DB制約・FK・再生成・ロールバック・互換性の検証 |

食品Excel取込・実データseed・栄養/材料費計算・料理再計算・ML統合・業務APIはC03以降の実装場所を残しています。依存とロックは変更していません。

## テスト

```bash
uv run --locked pytest -q
```

2026-12-14に既存の仮想環境で101件成功しました。FastAPI TestClientのHTTPX利用について既存の非推奨警告が1件あります。依存の追加・更新は今回の範囲に含めていません。[検証記録](../docs/testing.md)を参照してください。

[全体README](../README.md) / [API契約](../docs/contracts/api.md) / [Cの作業メモ](../docs/owners/C-internal.md)

# FastAPI・サーバー側（C）

C01/C02（API型・SQLite）とC03〜C05（食品取込・55材料対応・価格マスター・栄養/材料費計算）を実装済みです。Python 3.12・FastAPI・Pydantic v2・標準sqlite3・Excel読込用openpyxlを使います。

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

公開HTTPルートはhealthのみです。栄養・価格計算はPython関数/CLIから呼べます。画像解析・推薦・料理詳細のHTTP接続、ML読込はC06以降で行います。未登録ルートは共通エラー`NOT_FOUND`の404を返します。

## DB初期化

`server-side/`内で実行します。

```bash
uv run --locked python scripts/init_db.py
```

`data/food_master.db`に9テーブルを新規作成します。初期CSV seedは空で、このコマンドだけでは実データを入れません。DDLと任意CSV seedの取込を1トランザクションで行い、失敗時はロールバックして今回のDBファイルも除去します。食品・材料・価格は次の専用CLIで取り込みます。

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

## 食品・材料・価格を作る

`server-side/`で実行します。DBを初期化した後の手順です。

```bash
uv run --locked python scripts/download_material_sources.py
uv run --locked python scripts/import_foods.py
uv run --locked python scripts/import_materials.py --labels ../ml/labels/ingredients_v1.csv > data/material-coverage.json
```

取得CLIだけがネットを使います。公式資料6ファイルを`data/sources/`へ置き、固定したSHA-256を検証します。取込はローカルファイルだけを読みます。`--source-dir`・`--db`で別の入力/DBを選べます。Bのモデル受領時は、`--labels <モデルディレクトリ>/ingredient_labels.json`でも照合できます。相対CLIパスは実行ディレクトリ基準です。

| データ | 初期採用内容 |
| --- | --- |
| 成分表 | 文科省・八訂増補2023、2026-03-27訂正済み本表の2,538食品・19成分。関連114訂正値を照合 |
| ML材料 | v1の55材料IDをそのまま登録。v1.0.0/v1.1.0の材料CSVと照合 |
| 食品対応 | 45材料。品種・部位・調理状態の仮定はapproximateと理由を保持。残る10材料は未対応 |
| 小売物価統計 | 2026年10月・東京都区部・税込、24材料 |
| 家計調査 | 同月・全国・二人以上世帯の公表平均価格、20材料。表記の空白/折返し、分類/結果コードの差を補正 |
| 価格対応 | 44材料。代理換算の採用範囲で全額43・部分1。残る11材料は理由付きで未登録 |
| サーバー内部材料 | 購入49区分・加工27区分を`price:*` IDで保持。MLラベルには追加しない |

[出典・換算方法・更新方針](seed/materials/README.md)と[55材料一覧](seed/materials/coverage.md)を確認してください。価格は小売物価統計と家計調査の候補から、品目・購入単位・調理状態・係数を追跡できるものを選びます。統計分類が広い材料へ価格を自動割当しません。元資料/版/ハッシュ、食品対応、価格/係数の根拠をDBのメタデータ・備考にも保存します。取込後も料理は生成しません。

価格用の購入区分と栄養用の食品対応を独立させています。加工材料→親材料→購入材料をたどり、可食部間の各歩留まりを乗算して購入重量へ戻します。卵白ゆで→全卵ゆで→殻つき卵等の複数段にも対応します。経路・係数根拠・統計の代理価格を備考と警告へ残し、未知の係数は1にしません。

牛・豚・鶏、胸/もも、精白米/玄米、小麦粒/小麦粉の種類を別区分にします。MLのbeef/steak等は購入区分を共有します。強力粉等の個別価格がない場合は、明記した分類平均で近似します。原料区分までたどれても歩留まりや単価が不明なら価格未登録です。ローストポテトは油等を除いたいも分だけなのでpartialです。

料理配合6材料、穀類3材料の加工換算、オリーブの出典、ヤムの種類確認、およびローストポテトの油/調味料は[担当Cの後続作業](../docs/owners/C-internal.md)に記録しています。C06は内部`price:*`材料も利用できますが、価格行の有無だけで完全と判定せず、C05の状態と未計算成分を確認してください。

再取込は同じ材料IDの行を更新し、採用表から外した対応/価格を削除します。各取込CLIはトランザクションで更新し、失敗時は全変更を戻します。食品更新は全料理、材料/価格更新は関連料理を無効にし、C06の再計算が済むまで推薦対象にしません。別DBへの再生成で確認してから使用してください。

## 栄養・価格計算を確認する

```bash
uv run --locked python scripts/calculate_materials.py \
  --prediction examples/material_prediction.json --as-of 2026-12-15
```

この入力は**手書きの確認用重量**です。推論結果・精度評価ではありません。実際のML出力JSONも同じ6項目の形式で渡せます。重量gとスコアを再換算・再閾値処理せずに受け取り、`calculate_analysis(repository, prediction, analysis_id=...)`がC01の応答型を組み立てます。HTTP公開はC08です。

実資料で、ごはん210g＋ゆでブロッコリー90g＋その他20gの例は、既知分354.6kcal・推定材料費182円、栄養/価格とも`partial`になります。その他20gを既知食品へ再配分しません。利用者入力の実費は算出しません。

`calculate_nutrition`・`calculate_pricing`も材料ごとの重量から直接呼べます。NULLと既知の0、微量・推定値、未対応、価格欠損/経過日数、換算上の仮定を保持します。金額はDecimalで合算し、最後に整数円へ四捨五入します。材料表示と合計の丸め差は警告を返します。日本時間の今日を基準日に使い、日時列はUnixミリ秒です。

## healthの状態

| status | model_loaded | database_ready | 意味 |
| --- | --- | --- | --- |
| `scaffold` | false | false | DBなし/未準備でもプロセスは起動している |
| `degraded` | false | true | DBスキーマを利用可能。モデルはまだ未接続 |
| `ok` | true | true | 型として定義済み。モデル統合後に使用する |

`database_ready`はDB構造の準備判定です。空の9テーブルでもtrueになり、食品/価格の充足や料理・モデルの準備完了を保証しません。55材料の充足は取込CLIのレポートで確認します。モデル読込はC07なので、現状のhealthで`model_loaded`がtrueになることはありません。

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
| `app/materials/` | 出典検証、Excel読込、55材料/価格取込、網羅状況レポート |
| `app/materials/price_catalog.py` | 購入区分・加工経路・ML価格対応の型検証、循環/不明親/累積歩留まり検査 |
| `seed/materials/` | 取得記録・材料対応・購入単位/係数・初期対応一覧 |
| `app/services/{materials,nutrition,pricing,analysis}.py` | ML形式の入力検証・栄養/価格計算・応答組立 |
| `scripts/{download_material_sources,import_foods,import_materials,calculate_materials}.py` | 取得・取込・計算の短いCLI入口 |
| `examples/contracts.json` | 仮のJSON例。実データ・seedと区別する |
| `tests/` | 契約、共通エラー、DB制約・FK・再生成・ロールバック・互換性の検証 |

料理再計算・ML読込・業務HTTP APIはC06以降です。コード変更は`server-side/`のみ、後続作業と契約・出典・検証の記録は`docs/`にも反映しています。手順と価格経路は本READMEと`seed/materials/`を参照してください。

## テスト

```bash
uv run --locked pytest -q
```

2026-12-15に172件成功。合成Excelによる表記・単位・正誤照合、ML ID照合、価格選択、複数段加工、栄養未対応でも価格計算できること、部分値、0/欠損、円丸め・範囲、内部材料の廃止/FK・独自ID衝突時のロールバック、計算CLIを検証しています。テストにネット接続や原資料配置は不要です。公式6資料による実取込・再取込と計算も確認しました。FastAPI TestClientの既存の非推奨警告1件があります。実モデルは未配置のため、実画像推論は未検証です。

[全体README](../README.md) / [API契約](../docs/contracts/api.md) / [Cの作業メモ](../docs/owners/C-internal.md)

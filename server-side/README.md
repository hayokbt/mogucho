# FastAPI・サーバー側（C）

C01〜C06（API型・SQLite、食品/55材料/価格取込、栄養/材料費計算、標準料理11品と料理詳細API）を実装済みです。Python 3.12・FastAPI・Pydantic v2・標準sqlite3・Excel読込用openpyxlを使います。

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

公開HTTPルートはhealthと`GET /api/v1/recipes/{recipe_id}`です。栄養・価格計算はPython関数/CLIからも呼べます。画像解析・推薦・ML読込はC07以降です。未登録ルートは共通エラー`NOT_FOUND`の404を返します。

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
| サーバー内部材料 | 購入52区分・加工27区分の79件を`price:*` IDで保持。MLラベルには追加しない |

[出典・換算方法・更新方針](seed/materials/README.md)と[55材料一覧](seed/materials/coverage.md)を確認してください。価格は小売物価統計と家計調査の候補から、品目・購入単位・調理状態・係数を追跡できるものを選びます。統計分類が広い材料へ価格を自動割当しません。元資料/版/ハッシュ、食品対応、価格/係数の根拠をDBのメタデータ・備考にも保存します。取込後も料理は生成しません。

価格用の購入区分と栄養用の食品対応を独立させています。加工材料→親材料→購入材料をたどり、可食部間の各歩留まりを乗算して購入重量へ戻します。卵白ゆで→全卵ゆで→殻つき卵等の複数段にも対応します。経路・係数根拠・統計の代理価格を備考と警告へ残し、未知の係数は1にしません。

牛・豚・鶏、胸/もも、精白米/玄米、小麦粒/小麦粉の種類を別区分にします。MLのbeef/steak等は購入区分を共有します。強力粉等の個別価格がない場合は、明記した分類平均で近似します。原料区分までたどれても歩留まりや単価が不明なら価格未登録です。ローストポテトは油等を除いたいも分だけなのでpartialです。

MLの複合料理6材料への配合適用、穀類3材料の加工換算、オリーブの出典、ヤムの種類確認、およびMLのローストポテトへの油/調味料の適用は[担当Cの後続作業](../docs/owners/C-internal.md)に記録しています。C06の標準料理と、写真内のML材料の配合は別です。同じ名前だけで標準分量をML重量へ適用しません。

再取込は同じ材料IDの行を更新し、採用表から外した対応/価格を削除します。各取込CLIはトランザクションで更新し、失敗時は全変更を戻します。食品更新は全料理、材料/価格更新は関連料理を無効にし、次の再計算が済むまで詳細API・推薦対象にしません。別DBへの再生成で確認してから使用してください。

## 料理マスターを作る・更新する（C06）

食品・材料/価格の取込後に、同じDBへ実行します。材料や単価の再取込後もこのコマンドが必要です。

```bash
uv run --locked python scripts/rebuild_recipes.py \
  --as-of 2026-12-15 --require-complete > data/recipe-build-report.json
curl http://127.0.0.1:8000/api/v1/recipes/rice_white
```

`--db`・`--catalog`でDBと料理JSONを指定できます。相対パスは実行ディレクトリ基準、既定catalogは`server-side/seed/recipes/catalog.json`です。`--as-of`省略時は日本時間の今日を使います。価格統計の対象月は変わりません。

初期11品は、本アプリで定めた1人前の計算用標準分量です。外部URLは調理参考で、リンク先そのものの栄養・価格を再現するものではありません。本文・画像は保存しません。白米/玄米、鶏もも/むね、さけ、野菜、卵、いも、豆腐を含み、食品状態を確認した内部材料16件の栄養対応を追加します。塩・なたね油・バターの購入区分3件は、既存の小売物価統計から価格を取得します。ML55IDと既存45食品対応は維持します。

材料重量は宣言状態の可食部g、`serving_weight_g`は別に定義した仕上がり重量です。`prepared`は食べる状態、`raw_input`は投入時の状態です。投入重量を仕上がり重量へ自動正規化しません。生卵から計算するスクランブルエッグでは、加熱による成分損失が未補正であることを注記します。

再計算はC05を使い、価格`estimated`の料理だけを有効化します。部分/不明価格の新規料理は登録せず、既存料理は以前の完全値を残して無効化します。未知を0円にしません。`--require-complete`指定時は1品でも価格を算出しきれなければ全更新を戻します。カタログから除いた管理対象料理は無効化し、独自の料理は保持します。独自IDとの衝突は失敗させます。

詳細APIは既存6項目に、Androidの材料表示用`ingredients`（ID・名前・g・`weight_basis`）と`calculation_note`を追加します。部分集計になる栄養項目は`null`を返し、既知分だけの値を完全値として表示しません。計算条件・既知分・警告・カタログハッシュ・入力マスターの識別値は`recipe_nutrition.nutrition_source`へ保存します。無効/未登録IDは404、DB未準備や材料更新後の古いキャッシュは503です。GETは読取専用で、再計算・外部アクセス・モデル読込を行いません。

2026-12-15の実資料で11品すべて全額推定でき、ごはん150gは234kcal・51円です。[料理の定義・出典・更新条件](seed/recipes/README.md)を参照してください。AndroidのAPI接続と推薦処理は後続です。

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
| `app/recipes/`・`seed/recipes/` | 標準料理定義、材料状態の照合、C05再計算・監査記録 |
| `app/services/recipes.py`・`app/api/recipes.py` | 有効な料理詳細の読取・公開、古い計算結果の検出 |
| `scripts/rebuild_recipes.py` | 料理再計算の短い入口。実処理は`app/recipes/`へ委譲 |
| `examples/contracts.json` | 仮のJSON例。実データ・seedと区別する |
| `tests/` | 契約、共通エラー、DB制約・FK・再生成・ロールバック・互換性の検証 |

ML読込・画像解析・推薦APIはC07以降です。コード変更は`server-side/`のみ、後続作業と契約・出典・検証の記録は`docs/`にも反映しています。

## テスト

```bash
uv run --locked pytest -q
```

2026-12-15に198件成功。材料取込・計算に加え、料理再生成、単価変更、部分栄養のnull化、価格欠損/部分価格の除外、既知0円、独自料理の保持、全更新のロールバック、別ディレクトリからのCLI、詳細APIの200/404/422/503を検証しています。テストにネット接続や原資料配置は不要です。公式6資料による11品の生成と、再取込→無効化→再計算→API再公開も確認しました。FastAPI TestClientの既存の非推奨警告1件があります。実モデル推論・Android通信結合・推薦は未検証です。

[全体README](../README.md) / [API契約](../docs/contracts/api.md) / [Cの作業メモ](../docs/owners/C-internal.md)

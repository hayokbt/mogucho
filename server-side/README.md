# FastAPI・サーバー側（C）

2026-12-16、第3段階`c/remove-price-budget`で[価格・予算機能の廃止](../docs/price-budget-removal.md)に対応しました。解析/推薦/料理の型・JSON例・OpenAPIから金額/予算を削除し、食品・材料・料理の栄養計算を継続します。MLコード・55ID・推論の6項目は変更していません。

公開APIはhealthと`GET /api/v1/recipes/{recipe_id}`です。解析・推薦は型とPythonの栄養計算/応答組立までで、HTTPルート・ML読込・推薦探索は未実装です。AndroidのAPI通信も未接続です。[API契約](../docs/contracts/api.md)・[データ契約](../docs/contracts/data.md)を参照してください。

## 起動

Python 3.12・FastAPI・Pydantic v2・SQLite・openpyxlを使用します。リポジトリ直下から:

```bash
cd server-side
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

healthは<http://127.0.0.1:8000/api/v1/health>、API文書は<http://127.0.0.1:8000/docs>です。DB/モデルなしでも起動します。`MOGUCHO_DB_PATH`の既定は`data/food_master.db`、相対値はserver-side基準です。`MOGUCHO_MODEL_DIR`は配置先の予約設定で、現コードはモデルを読みません。

DB準備判定はapplication_id・version 2・8テーブル・列/FKです。空DBでも構造が揃えば`database_ready: true`、モデル未読込で`degraded`です。データ充足や推論準備の保証ではありません。旧version 1は明示移行まで未準備と扱います。接続は既存DBだけを開き、既定は読取専用です。

## 新規DBと栄養マスター

`server-side/`で実行します。`init_db.py`は新規パス専用で、既存DBを上書きしません。

```bash
uv run --locked python scripts/init_db.py
uv run --locked python scripts/download_material_sources.py
uv run --locked python scripts/import_foods.py
uv run --locked python scripts/import_materials.py --labels ../ml/labels/ingredients_v1.csv > data/material-coverage.json
uv run --locked python scripts/rebuild_recipes.py > data/recipe-build-report.json
```

取得対象は文科省の訂正済み本表・正誤表の2資料だけです。固定版とSHA-256を検証し、価格統計・分類・歩留まり資料は要求しません。取得済み食品資料だけでも生成できます。

食品取込は2,538食品・19成分、材料取込はML55材料・45食品対応です。料理再計算で栄養用内部16材料を独立登録し、61食品対応・標準11品を生成します。新規DBは合計71材料です。互換用の`price:*`IDはそのままですが、単価・購入重量の計算には使いません。既存材料/独自料理IDとの衝突は拒否します。

別DBは`--db`、食品資料は`--source-dir`、料理定義は`--catalog`を指定します。材料取込は資料ディレクトリを必要としません。CLIの相対パスは実行ディレクトリ基準です。価格専用の`--require-complete`と`--as-of`は削除しました。栄養完全性へ意味を流用しません。任意CSVは[seed/README](seed/README.md)を参照してください。

## 既存v1 DBの移行

サーバーを停止し、SQLiteのbackup機能等で既存DBのバックアップを保管した後、対象を明示して実行します。元のDBへ`init_db.py`を再実行する必要はありません。

```bash
uv run --locked python scripts/migrate_db.py --db data/food_master.db
```

v1だけを対象とし、価格テーブル/料理価格列/価格順索引を除去します。食品・材料・食品対応・構成・独自料理・URL・作成/更新日時・出典を保持し、料理栄養を再計算します。新方式のキャッシュに旧価格警告/識別値はコピーしません。元の栄養出典JSONと料理catalog記録は`dataset_metadata`の`schema-v1-recipe-sources`に履歴として保管し、新キャッシュの計算には使いません。旧統計の取得記録も履歴として残ります。

再有効化するのは栄養条件を満たす現行の標準料理、または元から有効な独自料理です。引退済みの標準料理・無効な独自料理は無効のままです。構成や栄養が不明なら有効化しません。旧CSVの材料状態情報がない場合は現在の食品対応状態の可食部gとして扱い、材料一覧はその対応から作ります。独自料理を標準catalogで上書きしません。

DDL・栄養再計算・最終検証を1トランザクションで行い、途中失敗時は旧列/索引/値/versionへ戻します。存在しないDB、別アプリDB、不整合な旧DB、v2の再移行は拒否します。移行では参照のある内部材料を削除しないため、既存DBの材料数は新規DBと異なります。

## 栄養・料理の更新

栄養は宣言状態の可食部gに比例配分します。19項目の単位・微量/推定/欠損フラグ・状態の近似理由を保持し、未知を0にしません。解析の部分値は既知分と状態/警告で返します。料理キャッシュは欠損寄与のある項目をnullにし、公開栄養値が少なくとも1項目ある料理を有効化します。全不明は無効です。

`prepared`/`raw_input`と仕上がり重量を独立に保持し、加熱損失未補正等の注記を継続します。標準分量はアプリ独自、外部URLは調理参考で本文/画像は保存しません。[料理](seed/recipes/README.md)・[食品資料](seed/materials/README.md)を参照してください。

食品/材料取込後は料理を再計算します。GETは読取専用で、食品・材料・成分・重量・状態の更新を識別して古いキャッシュを503にします。未登録/無効料理は404です。管理対象から外した料理は無効化し、独自料理は維持します。

```bash
uv run --locked python scripts/calculate_materials.py --prediction examples/material_prediction.json
uv run --locked pytest -q
```

計算CLIの例は手書きの重量で、実モデル出力ではありません。検証結果は[テスト記録](../docs/testing.md)へ。生成DB/原資料はGit対象外です。プロフィール・食事画像・履歴はサーバーへ永続保存しません。

# FastAPI・サーバー側（C）

2026-12-18: 解析APIから表示用信頼度を削除し、料理名は「食事」を初期値にしました。栄養対応は代表食品/固定配合で55/55材料です。[変更・検証・更新手順](../docs/hackathon-server.md)。MLコードは変更していません。

2026-12-16、第3段階`c/remove-price-budget`で[価格・予算機能の廃止](../docs/price-budget-removal.md)に対応しました。解析/推薦/料理の型・JSON例・OpenAPIから金額/予算を削除し、食品・材料・料理の栄養計算を継続します。MLコード・55ID・推論の6項目は変更していません。

公開APIはhealth・`POST /api/v1/meals/analyze`・`POST /api/v1/recommendations`・`GET /api/v1/recipes/{recipe_id}`です。2026-12-17にCPUモデルの任意読込、画像解析、栄養に基づく料理推薦を実装しました。AndroidのAPI通信も実装済みです。[API契約](../docs/contracts/api.md)・[データ契約](../docs/contracts/data.md)を参照してください。

2026-12-19: このPCでモデルv1.1.0を取得し、専用のv2 DBと実写真で4 APIのHTTP 200を確認しました。Pixel 5a（Android 14）からのLAN検出・用意済み写真の解析・保存/編集/削除・推薦と、サーバーのポート変更への追従も成功しました。[起動・試験手順](../docs/lan-device-testing.md)・[実機試験記録](../docs/device-test-2026-12-19.md)を参照してください。

## 起動

Python 3.12・FastAPI・Pydantic v2・SQLite・openpyxl・Pillowを使用します。リポジトリ直下から:

```bash
cd server-side
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

healthは<http://127.0.0.1:8000/api/v1/health>、API文書は<http://127.0.0.1:8000/docs>です。DB/モデルなしでも起動します。`MOGUCHO_DB_PATH`の既定は`data/food_master.db`、相対値はserver-side基準です。`MOGUCHO_MODEL_DIR`を指定すると起動時に1度だけCPUモデルを読みます。未指定ならMLをインポートせず、PyTorchなしで起動します。読込失敗時も起動を継続し、解析は503 `MODEL_NOT_READY`を返します。

DB準備判定はapplication_id・version 2・8テーブル・列/FKです。空DBでも構造が揃えば`database_ready: true`、モデル未読込で`degraded`です。データ充足や推論準備の保証ではありません。旧version 1は明示移行まで未準備と扱います。接続は既存DBだけを開き、既定は読取専用です。

## 任意のCPUモデル接続

2026-12-19: 非料理画像の登録を防ぐ料理判定モデルを必須にしました。`inference` extraの同期後に、`uv run --locked --extra inference python scripts/download_food_detector.py`を一度実行してください。LAN起動の環境では`--extra lan`も付けます。モデル未配置ではhealthの`model_loaded`はfalse、解析は503となります。非料理の画像は422 `NOT_FOOD_IMAGE`です。[判定・配置・検証手順](../docs/non-food-rejection.md)を参照してください。

同一LANでIPを手入力せずに使う場合は、`uv sync --locked --extra inference --extra lan`を実行し、下記の環境変数を設定したうえで`uv run --locked --extra inference --extra lan python scripts/run_lan.py`を使用します。AndroidのDebug版で「LAN内のサーバーを探す」から選択すると、以後のIP・ポート変更を自動で解決します。名前の指定・専用DB・接続手順は[LAN実機試験](../docs/lan-device-testing.md)を参照してください。

Bから受領した同一版の3ファイル（重み・設定・ラベル）を`models/ingredient_model/v1.1.0/`等に配置します。実ファイルはこのリポジトリに含みません。`server-side/`で:

```bash
uv sync --locked --extra inference
PYTHONPATH=../ml/src MOGUCHO_MODEL_DIR=models/ingredient_model/v1.1.0 uv run --locked --extra inference uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

上記はbash用です。PowerShellでは`$env:PYTHONPATH="../ml/src"`、`$env:MOGUCHO_MODEL_DIR="models/ingredient_model/v1.1.0"`を設定して同じ`uv run --locked --extra inference ...`を実行します。`inference` extraはBと同じtorch/torchvision版を使用し、Linux/WindowsはCPU配布、macOSはPyPIから導入します。学習用依存は不要です。`PYTHONPATH`でGit内のMLコードを参照し、サーバーから`sys.path`を書き換えません。

モデルはアプリ単位で`IngredientPredictor(..., device="cpu")`を保持します。ML実装が`eval()`・`inference_mode()`を適用し、同時推論は直列化します。起動時に55ラベルのID/index・label v1・出力数・モデル版・入力色/サイズ/正規化・重量単位を照合します。解析時は同じ読取スナップショット内でDBの有効なモデル材料55IDも照合し、不一致は503 `DATABASE_NOT_READY`です。healthの`model_loaded`はモデル単体の読込状態で、DBのデータ充足とは独立です。

## 解析・推薦の呼出し

```bash
curl -F 'image=@meal.jpg;type=image/jpeg' http://127.0.0.1:8000/api/v1/meals/analyze
curl -H 'Content-Type: application/json' -d '{"current_nutrition":{"energy_kcal":520,"protein_g":20},"target_nutrition":{"energy_kcal":2000,"protein_g":60},"max_dishes":3,"limit":3}' http://127.0.0.1:8000/api/v1/recommendations
```

解析画像はJPEG/PNGを1枚、画像本体10,000,000バイト以下・25,000,000画素以下・1フレームです。容量をストリーム受信時に検査し、実形式・破損・全画素デコードも検証してEXIF方向を適用します。画像や結果は一時ファイルも含めディスクへ保存しません。モデル未準備は503、DB未準備/モデル材料不一致は503、推論出力不正は500です。

推薦はマスターから重複なし1〜3品の全組合せを評価し、最大3候補を返します。現在値と正の目標値が既知かつ非部分値の項目を等重みで比較し、目標距離の改善量が大きい順、同点は品数・料理ID順です。改善なしや比較項目なしは空配列です。比較項目の欠損候補、摂取済み分を含む上限を保証できない候補は除外します。欠損合計はnullのままです。[確定した評価式と同点順位](../docs/contracts/api.md#c09-推薦評価ルール2026-12-17確定)を参照してください。古い/欠落キャッシュは503とし、HTTP処理で再計算はしません。推薦はモデル不要です。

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

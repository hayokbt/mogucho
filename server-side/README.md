# FastAPI・サーバー側（C）

2026-12-15の[価格・予算廃止](../docs/price-budget-removal.md)により、栄養・材料/料理マスター・画像解析・栄養推薦へ整理します。今回は第1段階の文書更新だけです。現コードはC01〜C06の旧価格付き実装で、新契約への改修は第3段階`c/remove-price-budget`で行います。

## 変更後の仕様（未実装）

- 推定材料費・価格状態・単価マスター/取込・価格統計の取得を廃止する。
- 解析/推薦/料理詳細から金額/予算の項目を削除する。ダミー0円/nullの互換項目は残さない。
- 文科省の19栄養項目、ML55IDの検証、材料状態/近似/欠損と警告を維持する。
- 標準料理11品と内部16材料の栄養用登録を価格処理から独立させる。既存の`price:*`材料IDは互換性のため維持できる。
- 料理は栄養キャッシュを検証して有効化し、価格未登録を理由に除外しない。全栄養不明の料理は推薦候補から除外する。
- DB version 1・9テーブルからversion 2・8テーブルへ明示移行する。新規生成も用意し、独自料理や参照関係を保全する。
- `--require-complete`の価格完全性フラグを削除し、栄養の完全性へ意味を流用しない。

[API契約](../docs/contracts/api.md)・[データ契約](../docs/contracts/data.md)・[Cの作業一覧](../docs/owners/C-internal.md)が次期仕様です。Pydantic・OpenAPI・[examples/contracts.json](examples/contracts.json)・SQL・seedはまだ旧仕様です。MLのコード/ラベル/推論形式は変更しません。

## 現行コードの起動（第3段階の改修前）

Python 3.12・FastAPI・Pydantic v2・標準sqlite3・openpyxlを使います。リポジトリ直下から:

```bash
cd server-side
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

起動口は`app/main.py`、healthは<http://127.0.0.1:8000/api/v1/health>、API文書は<http://127.0.0.1:8000/docs>です。現在公開しているのはhealthと旧価格付き`GET /api/v1/recipes/{recipe_id}`です。解析/推薦ルートとML読込は未実装です。DB/モデルなしでも起動し、未準備をhealthへ反映します。

| 設定 | 意味 |
| --- | --- |
| `MOGUCHO_DB_PATH` | 既定`data/food_master.db`。相対値はserver-side基準 |
| `MOGUCHO_MODEL_DIR` | 配置先の予約設定。現コードはモデルを読まない |

接続は既存DBのみ、既定は読取専用でFKを有効化します。現コードはversion 1・識別子・9テーブル/列/FKを検証します。新version 2への移行処理はまだありません。

## 現行DBの生成手順（旧価格付き）

以下は改修前の実行確認用で、価格なし版の手順ではありません。`server-side/`で実行します。`init_db.py`は新規パス専用で、既存DBを上書きしません。

```bash
uv run --locked python scripts/init_db.py
uv run --locked python scripts/download_material_sources.py
uv run --locked python scripts/import_foods.py
uv run --locked python scripts/import_materials.py --labels ../ml/labels/ingredients_v1.csv > data/material-coverage.json
uv run --locked python scripts/rebuild_recipes.py --as-of 2026-12-15 --require-complete > data/recipe-build-report.json
```

現取得CLIは公式6資料のSHA-256を確認します。現材料CLIはML55材料、価格用内部79材料を登録し、料理CLIが16栄養対応を追加します。廃止前の結果は2,538食品・食品対応61件・価格119件・11料理です。現料理CLIは全額価格の料理だけを有効化し、取込後は再計算が必要です。この価格条件と資料依存は第3段階で除去します。

別パスは`--db`、資料は`--source-dir`、料理は`--catalog`を指定します。CLIの相対パスは実行ディレクトリ基準です。現汎用CSVとNULL/制約は[seed/README](seed/README.md)、出典は[材料README](seed/materials/README.md)を参照してください。現行の価格経路を新仕様の追加開発対象にはしません。

## 栄養・料理で維持する内容

原成分表は八訂増補2023・2026-03-27訂正済み本表の2,538食品・19成分で、関連114訂正値を照合します。ML55IDの食品対応は45件、未対応10件を理由付きで保持します。未対応や原資料の欠損を0に変えません。原資料/版/ハッシュ・単位・微量/推定フラグ・状態の近似を記録します。

材料gは宣言状態の可食部重量です。MLは調理後、料理では`prepared`/`raw_input`を区別し、仕上がり重量を別に持ちます。投入量を完成重量へ一律に正規化しません。卵等の加熱損失未補正を注記します。標準料理の分量はアプリ独自で、URLは調理参考です。本文/画像は保存しません。[料理の定義](seed/recipes/README.md)を参照してください。

栄養計算はPython関数と`scripts/calculate_materials.py`から実行でき、HTTP公開はC08です。現CLIには価格出力も残っており第3段階で外します。`examples/material_prediction.json`は手書きの確認用重量で、実推論/精度評価ではありません。

## health・構成・検証

DBなし/未準備は`scaffold`、現スキーマ利用可能/モデル未接続は`degraded`です。空DBでも構造が正しければ`database_ready: true`となり、食品/料理の充足は保証しません。現コードでモデルは読み込まないため`ok`にはなりません。

入口は短く保ち、DBは`app/database/`、材料取込は`app/materials/`、料理は`app/recipes/`、計算/応答は`app/services/`、HTTPは`app/api/`へ分離します。食品/材料/栄養更新後の料理無効化・再計算、GETで更新せず古いキャッシュを検出する仕組みは継続します。

```bash
uv run --locked pytest -q
```

廃止前の2026-12-15に198件成功、既存のTestClient非推奨警告1件。実資料で11品・再取込→404→再計算→200・localhost起動を確認済みです。価格なし版/DB移行は未実装・未検証です。実モデル/Android通信/推薦も未結合で、過去の成功を新仕様の検証完了と扱いません。[テスト記録](../docs/testing.md)に新しい結果を追記します。

生成DB/原資料はGit対象外です。プロフィール・食事履歴・画像はサーバーへ永続保存しません。

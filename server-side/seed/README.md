# 共通マスターCSV（C）

2026-12-15の[価格・予算廃止](../../docs/price-budget-removal.md)後は、8テーブルの食品/材料/料理栄養を扱います。`ingredient_prices.csv`と料理の価格/確認日列は廃止します。ML55IDと標準11品の栄養に必要な内部材料は維持します。SQL・初期化CLIはversion 2へ対応済みです。

8テーブルの新規生成と旧DBの明示移行を実装済みです。価格必須の旧CSVを新仕様へそのまま渡したり、0円で埋めたりしません。

## version 2のCSV仕様

`python scripts/init_db.py --seed-dir <フォルダ>`で、CSVをDB生成と同じトランザクションへ取り込みます。初期状態ではCSVを配置しておらず、架空の食品・栄養は登録しません。[契約用JSON例](../examples/contracts.json)をseedへ転用しないでください。

## ファイル名と取込順

1. `foods.csv`
2. `food_nutrition.csv`
3. `ingredients.csv`
4. `ingredient_food_mappings.csv`
5. `recipes.csv`
6. `recipe_ingredients.csv`
7. `recipe_nutrition.csv`
8. `dataset_metadata.csv`

必要なファイルだけを用意できます。ヘッダーは[DDL](../app/database/schema.sql)の列名と一致させ、必要な親行も提供します。未知のCSV名・列名、列数不一致、重複ヘッダー、型/制約/FK違反はファイル名・行番号付きで失敗し、全体をロールバックします。

## 値の形式

- UTF-8（BOM付きも可）、1行目はヘッダーです。CSVの引用符でカンマ・改行を含む文字列を扱えます。
- 空欄はNULLです。`0`は既知の0で、NULLと混同しません。省略した列にはDDLの既定値を使い、既定値のない必須列はエラーにします。
- 食品番号・食品群・材料IDは文字列として保持し、先頭0を落としません。
- INTEGER列は整数、REAL列は有限の数値です。栄養・重量は非負です。
- 日時はUnixミリ秒です。
- `value_flags_json`はJSONオブジェクトです。微量・推定・欠損等の原資料フラグをここへ記録します。
- 材料に対応食品がない場合は対応表の行を作りません。数値0や架空の食品番号で補いません。
- 価格列と`ingredient_prices.csv`は未知の列/CSVとして拒否します。料理の価格は不要です。

食品・55材料の初期マスターは[materials/](materials/README.md)のJSONと専用取込CLIで管理します。`init_db.py`はこのサブフォルダを読みません。共有可能な対応表・取得記録をGitへ入れ、元資料と生成DBは`server-side/data/`へ置きます。専用取込は、原表記・食品状態・出典を検証し、未知を0にしません。

標準料理11品は[recipes/catalog.json](recipes/catalog.json)で管理します。食品・材料取込後、`scripts/rebuild_recipes.py`で構成材料・栄養・出典を生成します。`init_db.py`は料理JSONも読みません。状態別の材料重量、栄養全不明時の無効化、外部URL、更新手順は[料理README](recipes/README.md)を参照してください。

汎用CSV由来の料理も有効なv2栄養キャッシュが必要です。旧v1 DBは移行CLIが既存構成から再計算します。v2へ独自料理をCSV投入する場合は、専用カタログと再計算CLIを使うか同等のv2計算記録を用意してください。

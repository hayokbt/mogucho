# 共通マスターCSV（C）

2026-12-15の[価格・予算廃止](../../docs/price-budget-removal.md)後は、8テーブルの食品/材料/料理栄養を扱います。`ingredient_prices.csv`と料理の価格/確認日列は廃止します。ML55IDと標準11品の栄養に必要な内部材料は維持します。今回はMarkdownのみで、以下のCSV仕様・SQL・JSON seed・CLIはまだ旧version 1です。

新しいseed/CSV制約・8テーブルへの生成/移行は第3段階で実装します。価格必須の旧CSVを新仕様へそのまま渡したり、0円で埋めたりしません。

## 以下は現行version 1のCSV仕様（改修前）

`python scripts/init_db.py --seed-dir <フォルダ>`で、CSVをDB生成と同じトランザクションへ取り込みます。初期状態ではCSVを配置しておらず、架空の食品・栄養・価格は登録しません。[契約用JSON例](../examples/contracts.json)をseedへ転用しないでください。

## ファイル名と取込順

1. `foods.csv`
2. `food_nutrition.csv`
3. `ingredients.csv`
4. `ingredient_food_mappings.csv`
5. `ingredient_prices.csv`
6. `recipes.csv`
7. `recipe_ingredients.csv`
8. `recipe_nutrition.csv`
9. `dataset_metadata.csv`

必要なファイルだけを用意できます。ヘッダーは[DDL](../app/database/schema.sql)の列名と一致させ、必要な親行も提供します。未知のCSV名・列名、列数不一致、重複ヘッダー、型/制約/FK違反はファイル名・行番号付きで失敗し、全体をロールバックします。

## 値の形式

- UTF-8（BOM付きも可）、1行目はヘッダーです。CSVの引用符でカンマ・改行を含む文字列を扱えます。
- 空欄はNULLです。`0`は既知の0で、NULLと混同しません。省略した列にはDDLの既定値を使い、既定値のない必須列はエラーにします。
- 食品番号・食品群・材料IDは文字列として保持し、先頭0を落としません。
- INTEGER列は整数、REAL列は有限の数値です。栄養・重量は非負、金額はAndroidのIntに合わせ0〜2,147,483,647円です。
- 日時はUnixミリ秒です。材料単価は購入基準価格・単位・数量・個数重量・可食部割合・重量変化比・出典・確認日を指定します。
- `value_flags_json`はJSONオブジェクトです。微量・推定・欠損等の原資料フラグをここへ記録します。
- 材料に対応食品・価格がない場合は対応表/価格の行を作りません。数値0や架空の食品番号で補いません。
- `recipes.price_yen`は事前計算した1人前の材料費が必須です。未知価格を0として登録しません。標準料理はC06の専用CLIで再計算し、完全な価格の料理だけを有効化します。

食品・55材料・価格の初期マスターは[materials/](materials/README.md)のJSONと専用取込CLIで管理します。`init_db.py`はこのサブフォルダを読みません。共有可能な対応表・取得記録をGitへ入れ、元資料と生成DBは`server-side/data/`へ置きます。専用取込は、原表記・食品状態・購入単位・出典を検証し、未知を0にしません。

標準料理11品は[recipes/catalog.json](recipes/catalog.json)で管理します。食品・材料/価格取込後、`scripts/rebuild_recipes.py`で構成材料・栄養・材料費・出典を生成します。`init_db.py`は料理JSONも読みません。状態別の材料重量、価格不明時の無効化、外部URL、更新手順は[料理README](recipes/README.md)を参照してください。

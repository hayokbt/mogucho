# 共通データ・保存責任（端末A / サーバーC）

基本設計v1.2 pp.8–13を参照します。2026-12-13時点でAndroidのRoom・DataStore・基準選択・栄養/実費/予算集計・経験値保存は実装済みです。2026-12-14にサーバー側のDB9テーブル・初期化・CSV取込・接続/検索とAPI型を実装しました。栄養/材料費計算・ML統合・業務APIは後続タスクです。

## 単位と値

| 値 | 共通方針 |
| --- | --- |
| 材料ID | B/Cで合意する安定した文字列。モデル更新後も意味を変えない |
| 食品番号 | TEXT。先頭0を保持し、材料IDとは別に持つ |
| 重量 | g。食品成分表は可食部100g、食事は1食、推薦料理は1人前 |
| 金額 | 0〜2,147,483,647の整数円（Android Intと同じ範囲）。サーバー価格計算の丸めはC05で決める |
| 存在スコア | 0〜1。正答率や重量精度を保証する値ではない |
| 日時 / 日付 | Unixミリ秒 / `YYYY-MM-DD`。日付集計は日本時間 |
| 欠損 | SQL NULL / JSON null。数値0と区別する |
| 状態 | 栄養・推定価格に`estimated` / `partial` / `unavailable` |

共通19栄養フィールドはAPI・Roomの`meal_nutrition`・サーバーの`food_nutrition`/`recipe_nutrition`で名前と単位を合わせます。

| フィールド | 単位 | 範囲 |
| --- | --- | --- |
| `energy_kcal` | kcal | 優先 |
| `protein_g`, `fat_g`, `carbohydrate_g`, `fiber_g`, `salt_equivalent_g` | g | 優先 |
| `calcium_mg`, `iron_mg` | mg | 優先 |
| `potassium_mg`, `magnesium_mg`, `zinc_mg` | mg | 追加候補 |
| `vitamin_a_ug`, `vitamin_b12_ug`, `vitamin_d_ug` | µg | 追加候補 |
| `vitamin_b1_mg`, `vitamin_b2_mg`, `vitamin_b6_mg`, `vitamin_c_mg`, `vitamin_e_mg` | mg | 追加候補 |

Androidは全19項目をnullableで保存・表示し、欠損・部分値を区別して集計します。サーバーの実際の計算対象範囲はC/Aで確定します。個人別参考値は現状エネルギーとたんぱく質だけです。

## Android: Room 7テーブル（A）

| テーブル | 内容 |
| --- | --- |
| `user_profiles` | 年齢・性別・身長・体重・活動量・参考値表示可否（`reference_eligible`） |
| `meals` | 日時・種別・料理名・解析ID・実費・推定価格・重量・状態・モデル版・警告・任意画像パス |
| `meal_ingredients` | 材料ID・名称の履歴スナップショット・重量・スコア・推定価格 |
| `meal_nutrition` | 1食分の共通19栄養値 |
| `budget_settings` | 1食・週・月の任意予算 |
| `characters` | 1プロフィールのキャラクター。レベル・XPは別保存せずログ合計から算出 |
| `experience_logs` | event_key・増減量・日時・任意の食事参照 |

食事・材料・栄養・経験値を同一トランザクションで保存します。`analysis_id`と経験値`event_key`を一意にして重複記録・付与を防ぎます。食事1件で10XP、100XPごとに成長しLv.10で最終段階です。編集時には解析値・XPを維持し、削除時はRepositoryが当該食事の経験値ログを削除してXPを取り消します。材料・栄養は食事削除時にCASCADEで削除します。食事を直接削除した場合のFKはSET NULLですが、通常の削除はRepositoryを通します。

食事の日時は未来日も保存できます。履歴は今日から最終保存日までの前後移動と、保存済み日付の選択に対応します。身長・体重の編集欄は保存値を丸めずに読み込みます。DBはversion 1、スキーマは`device-side/app/schemas/`です。今後の変更にはMigrationを追加します。

`DataStore`はAPI接続先・初回設定完了・テーマを保存します。通知設定は通知実装時に追加します。個人別基準の参照データは`device-side/app/src/main/assets/dietary_reference_2025.json`へ同梱済みです。18歳以上・妊娠授乳以外を対象とし、エネルギーとたんぱく質を表から選びます。身長・体重での補正は行いません。75歳以上の活動レベルIIIのエネルギーは未設定です。

## サーバー: SQLite 9テーブル（C）

| テーブル | 内容 |
| --- | --- |
| `foods` | 食品番号・食品群・名称・調理状態・廃棄率 |
| `food_nutrition` | 可食部100g当たり共通19栄養値・原資料フラグ |
| `ingredients` | 安定材料ID・和英名・元データID・有効/モデル対応 |
| `ingredient_food_mappings` | 1材料につき最大1食品対応、direct/approximate・理由 |
| `ingredient_prices` | 購入基準価格・単位・数量・個数重量・可食部割合・重量変化比・出典・確認日 |
| `recipes` | 料理ID・名称・1人前重量・生成価格・外部URL・有効状態 |
| `recipe_ingredients` | 料理と材料、1人前の調理後可食部重量 |
| `recipe_nutrition` | 1人前の共通19栄養値・出典 |
| `dataset_metadata` | データ名・版・出典URL・利用条件・取込日 |

DDLは[server-side/app/database/schema.sql](../../server-side/app/database/schema.sql)に実装済みです。SQLite STRICTテーブルを使用し、接続ごとに`PRAGMA foreign_keys=ON`を設定します。食品→食品栄養、材料→対応表/価格、料理→構成材料/料理栄養はCASCADEです。対応表で参照される食品と、料理で使用中の材料はRESTRICTで削除を防ぎます。重量・金額・栄養は非負、購入基準数量・係数は正値、可食部割合は0超〜1です。pieceの価格には個数重量が必須です。

DB versionは1、`application_id`と9テーブルの列定義で識別します。初期化は新規パス専用で、DDLと任意CSVを1トランザクションで確定します。失敗時はロールバックし、今回作成したDBも削除します。既存DBを上書きするオプションは設けていません。取込順・NULL・列名の扱いは[seed仕様](../../server-side/seed/README.md)を参照してください。標準パスは`server-side/data/food_master.db`、接続の既定は既存DBの読取専用です。

DBの初期化だけでは食品・材料・価格・料理の実データは入りません。C03以降で出典付きのマスターを作成します。`recipes.price_yen`は事前計算した既知価格が必須で、未知価格を0で補いません。

GT_Mensa_2025は実行用DBへ取り込みません。サーバーにプロフィール・食事履歴・画像は永続保存しません。

## 栄養・価格・予算

材料重量からの栄養・材料費計算と料理マスター再計算はCがサーバーで実装します。個人別目標、履歴の栄養集計、実費・残額・予算の計算はAが端末で実装し、算出済みの値を推薦APIへ渡します。

- 栄養: `Σ(推定可食部重量g / 100 × 100g当たり成分値)`。生/ゆで/焼きなど調理状態を合わせます。
- `Tr`は簡略化で0を保存して微量フラグを残し、括弧付き値は推定フラグを残します。`-`・空欄はNULLです。
- 購入重量: `調理後可食部重量 / (edible_ratio × cooking_yield_ratio)`。
- 基準重量: gramは`unit_quantity`、pieceは`unit_quantity × unit_weight_g`。
- 推定材料費: `購入重量 / 基準重量 × price_yen`。不明係数を1.0と仮定する場合は備考・警告を残します。
- 価格・対応表・材料を変えたら関連料理を再計算します。価格を完全に算出できる料理だけを推薦に使用します。

| 金額フィールド | 意味・使い道 |
| --- | --- |
| `meals.price_yen` | 利用者が入力した実費。予算消費の唯一の基準 |
| `meals.estimated_price_yen` | 推定材料費。実費の代用にしない |
| `recipes.price_yen` | 1人前の材料消費額。推薦で使用。購入パック総額ではない |

端末の実装は日本時間、週は月曜〜日曜、月は暦月です。残額は期間予算−実費で、超過時は負値も表示します。残日数は当日を含み、1日目安は`max(残額, 0) / 残日数`の整数円です。ホームの1食目安は設定済みの1食上限・週の1日目安・月の1日目安の最小値、全未設定ならnullです。未設定の予算はnull、0円予算は0です。期間内の未来日記録も支出に含みます。

保存確認用サンプルも通常の保存・実費/栄養集計・経験値付与の対象です。`model_version: sample-v1`と警告で識別し、履歴・詳細・栄養画面でサンプルを明示します。初期投入は行いません。推薦画面は引き続き固定サンプルで、端末の予算・栄養状況との連動はAPI接続時に行います。

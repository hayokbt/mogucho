# 共通データ・保存責任（端末A / サーバーC）

基本設計v1.2 pp.8–13を参照します。DB・Entity・計算は未実装です。

## 単位と値

| 値 | 共通方針 |
| --- | --- |
| 材料ID | B/Cで合意する安定した文字列。モデル更新後も意味を変えない |
| 食品番号 | TEXT。先頭0を保持し、材料IDとは別に持つ |
| 重量 | g。食品成分表は可食部100g、食事は1食、推薦料理は1人前 |
| 金額 | 整数円。サーバーの価格計算の丸めはC、端末の予算計算・表示はAが決め、API境界で合わせる |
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

全19項目を共通スキーマの案とし、取得できない値はnullです。実際の計算・表示の対象範囲はC/Aで確定します。

## Android: Room 7テーブル（A）

| テーブル | 内容 |
| --- | --- |
| `user_profiles` | 年齢・性別・身長・体重・活動量 |
| `meals` | 日時・種別・料理名・解析ID・実費・推定価格・重量・状態・モデル版・警告・任意画像パス |
| `meal_ingredients` | 材料ID・名称の履歴スナップショット・重量・スコア・推定価格 |
| `meal_nutrition` | 1食分の共通19栄養値 |
| `budget_settings` | 1食・週・月の任意予算 |
| `characters` | 1プロフィールのキャラクター |
| `experience_logs` | event_key・増減量・日時・任意の食事参照 |

食事・材料・栄養・経験値を同一トランザクションで保存します。`analysis_id`と経験値`event_key`を一意にして重複記録・付与を防ぎます。親削除時に食事の材料・栄養をCASCADE、食事参照の経験値ログはSET NULLを基本案とします。経験値の取消ルールはAが詳細設計します。

`DataStore`はAPI接続先・初回設定完了・テーマを保存します。通知設定は通知実装時に追加します。個人別基準の参照データは`device-side/app/src/main/assets/`へAが同梱します。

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

接続ごとに`PRAGMA foreign_keys=ON`。食品と対応表はRESTRICT、他の子テーブルはCASCADEを基本とし、料理で使用中の材料はRESTRICTとします。重量・金額・栄養は非負、購入基準数量・係数は正値、可食部割合は0超〜1。索引・その他制約は基本設計p.13を元にCがDDLへ反映します。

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

週は月曜開始、月は暦月、日本時間集計という基本案です。残額は期間予算−実費。残日数・複数予算の優先順位はAが詳細設計します。個人別摂取基準はAが端末で計算し、単日の推定値から不足や疾患を断定しない表示を設計します。

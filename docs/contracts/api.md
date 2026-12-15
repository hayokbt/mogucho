# A ↔ C: API契約（価格・予算廃止後の仕様）

更新日: 2026-12-15。[廃止方針と3段階の作業](../price-budget-removal.md)に基づく変更後の契約です。今回は文書のみを更新しています。現在のPydantic型・OpenAPI・[JSON例](../../server-side/examples/contracts.json)・料理詳細APIには旧価格項目が残り、第3段階で更新します。Androidの通信処理と解析/推薦HTTPルートは未実装です。

## ルートと送信内容

| メソッド | パス | Androidから送る情報 | 現在の実装 |
| --- | --- | --- | --- |
| GET | `/api/v1/health` | 本文なし | 公開済み |
| POST | `/api/v1/meals/analyze` | 食事画像1枚 | 型のみ。ルート未登録 |
| POST | `/api/v1/recommendations` | 摂取量・栄養目標・上限・部分値・品数/候補数 | 旧予算付き型のみ。ルート未登録 |
| GET | `/api/v1/recipes/{recipe_id}` | パスの料理ID | 旧価格付き応答で公開済み |

パスは継続しますが、金額項目の削除は破壊的変更です。第2段階のAndroidと第3段階のサーバーが揃ってから接続します。移行中は新契約の明示したサンプルを使い、旧サーバーのために0円や仮予算を送る方法は採りません。

UTF-8 JSON、重量g、存在スコア0〜1、重量/栄養は非負の有限値です。未知キー・数値文字列・数値としてのbooleanは拒否します。欠損nullと既知0を区別します。共通19栄養項目と単位は[データ契約](data.md)を参照してください。

## health（継続）

```json
{"status":"scaffold","model_loaded":false,"database_ready":false,"model_version":null}
```

HTTP 200はプロセスの起動確認です。両方未準備は`scaffold`、一方だけなら`degraded`、両方なら`ok`。モデル版は読込時のみ非nullです。現コードはモデル未接続なので`model_loaded`はfalseです。

`database_ready`はスキーマの準備判定で、食品・料理・栄養の充足は保証しません。現コードはversion 1・9テーブルを確認します。第3段階でversion 2・8テーブルへ更新し、旧DBは明示した移行まで未準備として扱います。価格マスターの有無は新しい準備条件に含めません。

## 画像解析（変更後・未実装）

JPEG/PNGを`multipart/form-data`の`image`で受信します。上限は10MB＝10,000,000バイトです。Androidから材料の手入力・材料一覧・実費・予算・プロフィールを送りません。サーバー内でMLを呼び、材料名・栄養・警告を付与します。

| 応答項目 | 意味 |
| --- | --- |
| `analysis_id` / `model_version` | 一時解析ID / モデル版 |
| `dish_name` / `dish_confidence` | 料理名とスコア。推定不可は両方null |
| `estimated_total_weight_g` / `unidentified_weight_g` | 総重量 / その他重量 |
| `ingredients[]` | `ingredient_id`, `name`, `estimated_weight_g`, `confidence` |
| `nutrition` | 共通19項目。nullable |
| `nutrition_status` | `estimated` / `partial` / `unavailable` |
| `warnings` | 未対応材料・成分欠損・状態の近似など、栄養/材料に関する警告 |

総重量＝出力材料重量合計＋その他重量、丸めの許容差0.1g、材料IDの重複禁止を継続します。料理名/スコアは両方指定か両方nullです。ML実装は現在、料理名を推定せず両方nullを返します。

栄養は全項目不明なら`unavailable`、欠損寄与や正のその他重量があれば`partial`、それ以外は`estimated`です。解析の部分値は既知分の合計であることを状態/警告で伝えます。`estimated`は材料認識や重量の正確さの保証ではありません。Androidは価格入力なしで記録でき、画像・プロフィール・履歴をサーバーへ永続保存しません。

新応答の形の例（値は契約確認用の仮データ。未記載の栄養項目はnull）:

```json
{
  "analysis_id": "example-analysis",
  "model_version": "example-only",
  "dish_name": null,
  "dish_confidence": null,
  "estimated_total_weight_g": 150.0,
  "unidentified_weight_g": 0.0,
  "ingredients": [{"ingredient_id":"white_rice","name":"白米ごはん","estimated_weight_g":150.0,"confidence":0.9}],
  "nutrition": {"energy_kcal":234.0},
  "nutrition_status": "partial",
  "warnings": ["契約確認用の仮データです。実推論結果ではありません。"]
}
```

## 栄養推薦（変更後・未実装）

| 入力 | 条件 |
| --- | --- |
| `current_nutrition` | 端末で集計した摂取済み19栄養値。省略時は全項目null |
| `target_nutrition` | 端末で選んだ個人別目標。省略時は全項目null |
| `nutrition_limits` | 栄養の上限制約。省略時は全項目null |
| `partial_nutrients` | 摂取済み値が既知分のみの項目名。重複不可、既定`[]` |
| `max_dishes` | 重複なし1〜3品、既定3 |
| `limit` | 最大1〜3候補、既定3 |

例: `current_nutrition: {"energy_kcal":520}`と`partial_nutrients: ["energy_kcal"]`は520が既知分だけであることを示します。未知を0に補完しません。プロフィール・履歴全件は送らず、目標/集計は端末で算出します。現在の個人別参考値はエネルギーとたんぱく質だけで、他の目標を0で埋めません。

```json
{
  "max_dishes": 3,
  "limit": 3,
  "current_nutrition": {"energy_kcal":520.0,"protein_g":20.0},
  "target_nutrition": {"energy_kcal":2000.0,"protein_g":60.0},
  "nutrition_limits": {},
  "partial_nutrients": ["energy_kcal"]
}
```

上の数値は契約説明用で、個人の基準値の指定ではありません。応答は`recommendations[]`で、各候補に`rank`・`score`・`recipes[]`・`total_nutrition`を含めます。料理要約は`recipe_id`・`name`・`serving_weight_g`の3項目です。rankは1から連番、候補なしは空配列です。

価格順・予算内探索・価格不明による除外は廃止します。有効料理を栄養基準で評価し、全栄養不明の料理は候補から外します。料理/摂取量の欠損や部分値を既知0として扱わず、評価できない項目を有利に加点しません。候補合計も欠損寄与のある項目はnullです。利用可能な比較項目がない場合は空配列とし、欠損で上限内と保証できない候補を「上限内」と扱いません。評価関数・重み・同点順位はC09で確定/検証します。推薦だけで食事やXPを保存しません。

## 料理詳細（変更後の型・現コードは旧価格付き）

`GET /api/v1/recipes/rice_white`等で、`recipe_id`・`name`・`serving_weight_g`・`nutrition`・`recipe_url`を返します。`ingredients`（既定`[]`）と`calculation_note`（既定null）は継続します。材料はID・名前・`weight_g`・`weight_basis`で、`prepared`は食べる状態、`raw_input`は投入時の可食部gです。投入量の和と仕上がり重量は独立です。

標準料理11品と外部URLを継続します。分量はアプリ独自の標準構成で、リンク先の分量や栄養値そのものではありません。欠損寄与のある栄養項目はnull。計算上の近似/加熱損失未補正の注記を維持します。本文・画像は保存せず、外部ブラウザで開きます。

IDは1〜128文字です。有効料理は200、未登録/無効は404 `RECIPE_NOT_FOUND`、DB/栄養キャッシュ未準備や入力変更後の再計算前は503 `DATABASE_NOT_READY`です。GETは読取専用で、再計算・外部取得・ML読込を行いません。

## 削除する旧契約項目

| 対象 | 削除項目 |
| --- | --- |
| 解析全体 | `estimated_price_yen`, `price_status`、価格専用警告 |
| 解析材料 | `estimated_price_yen` |
| 推薦入力 | `budget_yen` |
| 推薦候補 | `total_price_yen`, `remaining_budget_yen` |
| 料理要約/詳細 | `price_yen` |

削除項目をnull/0のダミーで残しません。OpenAPI・JSON例・送受信DTO・保存モデルを同じ契約に揃える作業は後続です。

## 共通エラー（継続）

応答形は`{"error":{"code":"…","message":"…"}}`です。

| HTTP | code | 条件 |
| --- | --- | --- |
| 400 | `INVALID_IMAGE` | 画像破損 |
| 404 | `RECIPE_NOT_FOUND` / `NOT_FOUND` | 料理なし / 未登録API |
| 405 | `METHOD_NOT_ALLOWED` | メソッド非対応 |
| 413 | `IMAGE_TOO_LARGE` | 容量超過 |
| 415 | `UNSUPPORTED_IMAGE_TYPE` | 形式非対応 |
| 422 | `VALIDATION_ERROR` | 入力不正 |
| 500 | `INTERNAL_ERROR` | 内部エラー |
| 503 | `MODEL_NOT_READY` / `DATABASE_NOT_READY` | モデル / DB未準備 |

内部例外や入力値をエラーへ露出しません。現コードで共通エラー処理は実装済み、解析/推薦の業務処理は未実装です。

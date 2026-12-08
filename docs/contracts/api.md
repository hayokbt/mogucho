# A ↔ C: API契約の作業メモ

基本設計v1.2 pp.4–5が根拠です。以下は実装予定の契約で、現在のOpenAPIに公開されているのはhealthだけです。

| メソッド | パス | 担当 | 現在 |
| --- | --- | --- | --- |
| GET | `/api/v1/health` | C（Aが呼ぶ） | 起動確認を実装済み |
| POST | `/api/v1/meals/analyze` | C（推論B、通信A） | コメントのみ・未登録 |
| POST | `/api/v1/recommendations` | C（通信A） | コメントのみ・未登録 |
| GET | `/api/v1/recipes/{recipe_id}` | C（通信A） | コメントのみ・未登録 |

UTF-8 JSON、重量g、金額は整数円、存在スコアは0〜1です。欠損は`null`、数値0とは区別します。

## health: 現在の応答

```json
{"status":"scaffold","model_loaded":false,"database_ready":false,"model_version":null}
```

HTTP 200はひな形プロセスの起動確認です。実モデル・DBの準備完了を意味しません。`scaffold`とモデル版`null`は今回追加した初期状態で、今後`ok`・起動失敗等の状態と準備完了判定をC/Aで合意します。既存の型はまだ`scaffold`だけです。

## 画像解析: 実装予定

JPEG/PNGを`multipart/form-data`の`image`に入れ、初期上限10MBで受け取ります。上限のバイト定義と画像処理時の制限は詳細設計で確定します。

| 応答項目 | 意味 |
| --- | --- |
| `analysis_id` / `model_version` | 一時解析ID / モデル版。解析IDはサーバーに保存しない |
| `dish_name` / `dish_confidence` | 料理名とスコア。分類不可は両方null |
| `estimated_total_weight_g` / `unidentified_weight_g` | 総重量 / その他重量 |
| `ingredients[]` | `ingredient_id`, `name`, `estimated_weight_g`, `confidence`, `estimated_price_yen` |
| `nutrition` | 共通19栄養フィールド。値はnullable |
| `nutrition_status` | `estimated` / `partial` / `unavailable` |
| `estimated_price_yen` / `price_status` | 参考材料費 / `estimated`・`partial`・`unavailable` |
| `warnings` | 未対応材料・欠損・仮定等 |

総重量は出力材料重量合計＋その他重量に一致させます。保存ボタンと実費入力を経てAndroidへ記録します。サーバーにプロフィール・画像・履歴は永続保存しません。

## 推薦: 実装予定

入力は`budget_yen`・`max_dishes`・`limit`・`current_nutrition`・`target_nutrition`・`nutrition_limits`です。Aが端末で算出した予算・摂取量・個人別目標を渡し、Cが推薦処理に使用します。プロフィールや全履歴は送りません。

応答は`recommendations[]`で、各候補に`rank`・`score`・`total_price_yen`・`remaining_budget_yen`・`recipes[]`・`total_nutrition`を含めます。各料理は`recipe_id`・`name`・`serving_weight_g`・`price_yen`を含みます。

初期案は重複なし1〜3品、最大3候補、予算超過不可、価格不明の料理は除外。候補なしは空配列です。推薦だけで摂取量や食費は記録しません。当日の部分栄養値の伝達形式は未決です。

料理詳細は`recipe_id`・`name`・`serving_weight_g`・`price_yen`・`nutrition`・`recipe_url`を返します。レシピ本文は持たず、Aが外部ブラウザを開きます。

## 共通エラー: 実装予定

```json
{"error":{"code":"INVALID_IMAGE","message":"画像を読み込めませんでした。"}}
```

| HTTP | code | 条件 |
| --- | --- | --- |
| 400 | `INVALID_IMAGE` | 画像破損 |
| 404 | `RECIPE_NOT_FOUND` | 料理なし |
| 413 | `IMAGE_TOO_LARGE` | 画像容量超過 |
| 415 | `UNSUPPORTED_IMAGE_TYPE` | 画像形式非対応 |
| 422 | `VALIDATION_ERROR` | 入力不正 |
| 500 | `INTERNAL_ERROR` | 内部エラー |
| 503 | `MODEL_NOT_READY` / `DATABASE_NOT_READY` | モデル / DB未準備 |

共通エラー処理は未実装です。未登録ルートはFastAPI標準404を返します。実装時にCがPydantic/OpenAPIとJSON例を整備し、AのKotlin DTOと照合します。

PDFの数値例は仮データです。将来モックを追加する場合はダミーであることを表示し、本モデルの検証結果と分けてください。

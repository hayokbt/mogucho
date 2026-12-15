# A ↔ C: API契約の作業メモ

基本設計v1.2 pp.4–5が根拠です。C01の型・共通エラーに加え、2026-12-15にC06の料理詳細を公開しました。HTTPルートはhealthと料理詳細です。未公開APIの型も`/openapi.json`の`components.schemas`で確認できます。JSON例は[server-side/examples/contracts.json](../../server-side/examples/contracts.json)にあります。

| メソッド | パス | 担当 | 現在 |
| --- | --- | --- | --- |
| GET | `/api/v1/health` | C（Aが呼ぶ） | プロセスとDBスキーマの準備確認を実装済み |
| POST | `/api/v1/meals/analyze` | C（推論B、通信A） | Pydantic型を実装済み・ルート未登録 |
| POST | `/api/v1/recommendations` | C（通信A） | Pydantic型を実装済み・ルート未登録 |
| GET | `/api/v1/recipes/{recipe_id}` | C（通信A） | C06実装済み。有効料理の詳細・材料・外部URL |

UTF-8 JSON、重量g、金額は整数円、存在スコアは0〜1です。欠損は`null`、数値0とは区別します。金額はAndroidの保存用Intに合わせ0〜2,147,483,647円、重量・栄養は非負の有限値、存在スコアは0〜1です。未知のキー・数値文字列・数値としてのbooleanは受け付けません。

## health: 現在の応答

```json
{"status":"scaffold","model_loaded":false,"database_ready":false,"model_version":null}
```

HTTP 200はプロセスの起動確認です。両方未準備は`scaffold`、どちらかだけ準備済みは`degraded`、両方準備済みは`ok`とします。モデル版は読込時のみ非nullです。現在はMLを読み込まないため`model_loaded`はfalseです。C02でDB構造が揃うと`database_ready: true`・`status: degraded`になります。空の9テーブルでもスキーマ準備済みと扱い、実データや材料対応の充足は保証しません。

## 画像解析: 実装予定

受信仕様はJPEG/PNG、`multipart/form-data`の`image`、上限10MB＝10,000,000バイトです。定数は`app/config.py`に定義済みで、実際の画像受信・容量検査はC08で実装します。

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

総重量は出力材料重量合計＋その他重量に一致させます（浮動小数点・小数1桁の丸めに対する検証許容差は0.1g）。材料IDの重複はエラーです。料理名・スコアは両方nullまたは両方指定とします。価格`unavailable`は価格null、それ以外は既知の価格を返します。栄養`unavailable`は全項目null、他の状態では少なくとも1項目の既知値が必要です。保存ボタンと実費入力を経てAndroidへ記録します。サーバーにプロフィール・画像・履歴は永続保存しません。

## 推薦: 実装予定

入力は`budget_yen`・`max_dishes`・`limit`・`current_nutrition`・`target_nutrition`・`nutrition_limits`です。Aが端末で算出した予算・摂取量・個人別目標を渡し、Cが推薦処理に使用します。プロフィールや全履歴は送りません。

応答は`recommendations[]`で、各候補に`rank`・`score`・`total_price_yen`・`remaining_budget_yen`・`recipes[]`・`total_nutrition`を含めます。各料理は`recipe_id`・`name`・`serving_weight_g`・`price_yen`を含みます。

契約は重複なし1〜3品、最大3候補（`max_dishes`・`limit`の既定値は3）です。候補のrankは1から連番、合計価格は料理価格合計、残予算は非負です。予算超過不可・価格不明除外の探索はC09で実装します。候補なしは空配列、推薦だけでは食事や食費を記録しません。

当日集計の部分値は追加の任意フィールド`partial_nutrients`（栄養項目名の重複なし配列、既定`[]`）で伝えます。例: `current_nutrition: {"energy_kcal":520}`と`partial_nutrients: ["energy_kcal"]`は520が既知分だけであることを示します。未知の値はnull/省略、既知の0は0です。摂取量・目標・上限制約は省略時すべてnullで、予算`budget_yen`だけは必須かつ非nullです。AndroidのDTO/送信処理への接続は後続タスクです。`nutrition_data_version`は今回追加していません。

## 料理詳細: 実装済み（C06）

`GET /api/v1/recipes/rice_white`等で、`recipe_id`・`name`・`serving_weight_g`・`price_yen`・`nutrition`・`recipe_url`の基本6項目を返します。価格は完全に算出できる1人前の参考材料費、栄養は19項目nullableです。欠損寄与がある項目はnullで、既知分だけの小さい値を完全値として返しません。

Androidの材料一覧に合わせ、任意項目`ingredients`（既定`[]`）と`calculation_note`（既定`null`）を追加しました。材料は`ingredient_id`・`name`・`weight_g`・`weight_basis`です。`prepared`は食べる状態、`raw_input`は投入時の状態の可食部gです。投入量の和と仕上がり重量は一致を保証しません。`calculation_note`は標準分量・加熱補正等の条件を示します。

初期11品の分量はアプリ独自の標準構成で、外部URLは調理参考です。リンク先と分量・調味料・栄養値が異なる場合があります。本文・画像は持たず、Aが外部ブラウザを開きます。Androidのデモ料理ID/数値は実seedとは別です。DTOと画面への接続はAの後続作業です。

IDは1〜128文字です。有効な料理は200、未知/無効IDは404 `RECIPE_NOT_FOUND`、不正入力は422です。DBなし/破損・栄養キャッシュ不備・材料更新後の古い計算結果検出は503 `DATABASE_NOT_READY`を返します。GETは読取専用で、再計算・外部URL取得・モデル読込を行いません。ML未配置でも、[取込・料理生成](../../server-side/README.md)を済ませたDBで利用できます。

## 共通エラー: 実装済み

```json
{"error":{"code":"INVALID_IMAGE","message":"画像を読み込めませんでした。"}}
```

| HTTP | code | 条件 |
| --- | --- | --- |
| 400 | `INVALID_IMAGE` | 画像破損 |
| 404 | `RECIPE_NOT_FOUND` / `NOT_FOUND` | 料理なし / 未登録API |
| 405 | `METHOD_NOT_ALLOWED` | メソッド非対応 |
| 413 | `IMAGE_TOO_LARGE` | 画像容量超過 |
| 415 | `UNSUPPORTED_IMAGE_TYPE` | 画像形式非対応 |
| 422 | `VALIDATION_ERROR` | 入力不正 |
| 500 | `INTERNAL_ERROR` | 内部エラー |
| 503 | `MODEL_NOT_READY` / `DATABASE_NOT_READY` | モデル / DB未準備 |

共通エラー処理を登録済みです。入力検証は422、内部例外は500の共通JSONへ変換し、入力値や内部例外の内容を応答へ露出しません。上記以外のHTTP例外は`HTTP_ERROR`と元のHTTP状態を返します。未登録ルートは`NOT_FOUND`、既知の業務エラーは`ApiError`で返します。解析・推薦は型だけで、HTTPルートは未実装です。

PDFの数値例は仮データです。将来モックを追加する場合はダミーであることを表示し、本モデルの検証結果と分けてください。

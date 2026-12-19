# A ↔ C: API契約（価格・予算廃止後の仕様）

更新日: 2026-12-18。[廃止方針と3段階の作業](../price-budget-removal.md)に基づく変更後の契約です。Pydantic型・OpenAPI・[JSON例](../../server-side/examples/contracts.json)・料理詳細APIを第3段階で更新済みです。解析/推薦HTTPルートと任意のCPUモデル読込を実装済みです。Androidは2026-12-18に撮影・4 API・Room保存・推薦/料理詳細・外部ブラウザを接続しました。通信の契約テストと実サーバーの未準備エラー表示を検証済みで、実モデルと実料理データによる成功系の結合確認は未実施です。

## ルートと送信内容

2026-12-19追記: [料理以外の画像の拒否](../non-food-rejection.md)を追加しました。解析前の料理判定で拒否した画像は422 `NOT_FOOD_IMAGE`、正の重量を持つ材料がない結果は422 `FOOD_NOT_RECOGNIZED`です。解析成功JSONの項目は継続し、拒否応答には解析IDを含めません。Androidは登録できない理由を表示し、食事・XPを保存しません。

| メソッド | パス | Androidから送る情報 | 現在の実装 |
| --- | --- | --- | --- |
| GET | `/api/v1/health` | 本文なし | 公開済み |
| POST | `/api/v1/meals/analyze` | 食事画像1枚 | 公開済み |
| POST | `/api/v1/recommendations` | 摂取量・栄養目標・上限・部分値・品数/候補数 | 公開済み（価格/予算なし） |
| GET | `/api/v1/recipes/{recipe_id}` | パスの料理ID | 価格なしの応答で公開済み |

パスは継続しますが、金額項目の削除は破壊的変更です。Androidの保存モデルとサーバーの型は価格なしで揃いました。Androidの通信は接続済みです。通常導線でサンプルへ自動切替せず、実モデル/実料理データでの成功系の結合確認は後続です。廃止項目を0/nullで残しません。

UTF-8 JSON、重量g、重量/栄養は非負の有限値です。存在スコアはML内部だけで使用します。未知キー・数値文字列・数値としてのbooleanは拒否します。欠損nullと既知0を区別します。共通19栄養項目と単位は[データ契約](data.md)を参照してください。

## health（継続）

```json
{"status":"scaffold","model_loaded":false,"database_ready":false,"model_version":null}
```

HTTP 200はプロセスの起動確認です。両方未準備は`scaffold`、一方だけなら`degraded`、両方なら`ok`。モデル版は読込時のみ非nullです。`MOGUCHO_MODEL_DIR`を指定した場合だけ起動時にCPUへ読み込みます。未指定・不整合・読込失敗ならfalse/nullのまま起動を継続します。ダミーへ自動切替しません。

`database_ready`はスキーマの準備判定で、食品・料理・栄養の充足は保証しません。現コードはversion 2・8テーブルを確認し、旧DBは明示した移行まで未準備として扱います。価格マスターの有無は新しい準備条件に含めません。

`model_loaded`には料理判定モデルの準備も必要です。`MOGUCHO_MODEL_DIR`を指定した解析用起動では、`MOGUCHO_FOOD_MODEL_DIR`（既定`models/food_detector/csatv2-v2`）の判定モデルも読み込みます。未配置・破損・読込失敗時は解析を省略して通さず、503 `MODEL_NOT_READY`です。

## 画像解析（実装済み）

JPEG/PNGを`multipart/form-data`の`image`で受信します。上限は画像本体10MB＝10,000,000バイト（境界値を含む）です。Content-Lengthに依存せず受信量を制限し、追加フィールド/複数画像・不完全なmultipartは422とします。画像はメモリー内で処理し、一時ファイルも作りません。multipart付帯情報は最大65,536バイトです。JPEG/PNGのMIMEと実体を照合し、構造検査と全画素のデコード、EXIF方向適用、RGB変換を行います。展開は25,000,000画素以下・1フレームに制限し、超過/アニメーション/形式不一致は400 `INVALID_IMAGE`とします。Androidから材料の手入力・材料一覧・実費・予算・プロフィールを送りません。サーバー内でMLを呼び、材料名・栄養・警告を付与します。

| 応答項目 | 意味 |
| --- | --- |
| `analysis_id` / `model_version` | 一時解析ID / モデル版 |
| `dish_name` | 初期名「食事」。利用者が端末で編集。信頼度は応答しない |
| `estimated_total_weight_g` / `unidentified_weight_g` | 総重量 / その他重量 |
| `ingredients[]` | `ingredient_id`, `name`, `estimated_weight_g` |
| `nutrition` | 共通19項目。nullable |
| `nutrition_status` | `estimated` / `partial` / `unavailable` |
| `warnings` | 未対応材料・成分欠損・状態の近似など、栄養/材料に関する警告 |

総重量＝出力材料重量合計＋その他重量、丸めの許容差0.1g、材料IDの重複禁止を継続します。ML内部は現在、料理名/スコアを両方nullで返します。公開APIではそれを初期名「食事」へ置き換え、スコアは返しません。

栄養は全項目不明なら`unavailable`、欠損寄与や正のその他重量があれば`partial`、それ以外は`estimated`です。解析の部分値は既知分の合計であることを状態/警告で伝えます。`estimated`は材料認識や重量の正確さの保証ではありません。Androidは価格入力なしで記録でき、画像・プロフィール・履歴をサーバーへ永続保存しません。

新応答の形の例（値は契約確認用の仮データ。未記載の栄養項目はnull）:

```json
{
  "analysis_id": "example-analysis",
  "model_version": "example-only",
  "dish_name": "食事",
  "estimated_total_weight_g": 150.0,
  "unidentified_weight_g": 0.0,
  "ingredients": [{"ingredient_id":"white_rice","name":"白米ごはん","estimated_weight_g":150.0}],
  "nutrition": {"energy_kcal":234.0},
  "nutrition_status": "partial",
  "warnings": ["契約確認用の仮データです。実推論結果ではありません。"]
}
```

## 栄養推薦（実装済み）

| 入力 | 条件 |
| --- | --- |
| `current_nutrition` | 端末で集計した摂取済み19栄養値。省略時は全項目null |
| `target_nutrition` | 端末で選んだ個人別目標。省略時は全項目null |
| `nutrition_limits` | 栄養の上限制約。省略時は全項目null |
| `partial_nutrients` | 摂取済み値が既知分のみの項目名。重複不可、既定`[]` |
| `max_dishes` | 重複なし1〜3品、既定3 |
| `limit` | 最大1〜3候補、既定3 |

例: `current_nutrition: {"energy_kcal":520}`と`partial_nutrients: ["energy_kcal"]`は520が既知分だけであることを示します。未知を0に補完しません。プロフィール・履歴全件は送らず、目標/集計は端末で算出します。Androidの個人別参考値は別のAブランチで19項目へ拡充します。上限だけの食塩等を摂取目標にせず、未設定項目を0で埋めません。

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

価格順・予算内探索・価格不明による除外は廃止します。有効料理を栄養基準で評価し、全栄養不明の料理は候補から外します。料理/摂取量の欠損や部分値を既知0として扱わず、評価できない項目を有利に加点しません。候補合計も欠損寄与のある項目はnullです。利用可能な比較項目がない場合は空配列とし、欠損で上限内と保証できない候補を「上限内」と扱いません。評価式・等重み・同点順位は末尾のC09ルールで確定しています。推薦だけで食事やXPを保存しません。

## 料理詳細（実装済み）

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

削除項目をnull/0のダミーで残しません。OpenAPI・JSON例・Android保存モデルを同じ契約に更新済みです。Androidの送受信モデル/通信も価格なしの契約に対応済みです。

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
| 422 | `NOT_FOOD_IMAGE` | 食べ物の画像と判定できない。解析ID・材料結果なし |
| 422 | `FOOD_NOT_RECOGNIZED` | 正の重量を持つ材料を確認できない。解析ID・材料結果なし |
| 500 | `INTERNAL_ERROR` | 内部エラー |
| 503 | `MODEL_NOT_READY` / `DATABASE_NOT_READY` | モデル / DB未準備 |

内部例外や入力値をエラーへ露出しません。解析/推薦を含む全公開APIで共通エラー処理を使います。画像検証の後にモデル/DBの準備を確認します。推論出力の契約違反は500 `INTERNAL_ERROR`です。


## C09 推薦評価ルール（2026-12-17確定）

価格・予算は評価しません。現在値と正の目標値がともに既知で、`partial_nutrients`に含まれない項目を比較集合Sとします。Sが空なら候補は空です。目標0は除算できないため評価対象外とし、必要なら上限制約0で指定します。

有効かつ最新の栄養キャッシュを持つ料理から、重複なし1〜`max_dishes`品の全組合せを調べます。全栄養不明の料理、およびSのいずれかを完全に計算できない組合せは除外します。候補合計は、1品でも欠損のある項目をnullとします。

上限Lの指定項目は、現在値Cが既知かつ非部分値で、候補合計Aも既知、かつC+A <= Lであることを必須とします。部分値・欠損では保証できないため除外します。上限は料理分だけでなく摂取済み分を含みます。

項目ごとの改善量は `abs(C/T - 1) - abs(C/T + A/T - 1)`、scoreはSでの単純平均です（全項目等重み）。目標超過も同じ尺度で減点します。scoreが正の候補のみ返し、改善なし/悪化は除外します。小数12桁で丸めたscoreの降順、同点は品数の昇順、さらに料理IDを昇順に並べたタプルの辞書順で決定します。rankは1から連番、`limit`件までです。比率・合計が有限値にならない候補は除外します。

有効料理のキャッシュが欠落・旧式・入力変更後なら503 `DATABASE_NOT_READY`とし、HTTP処理では再計算しません。探索対象の取得・鮮度検査は同一の読取スナップショットで行います。このスコアは組合せの比較用で、個人の医学的な栄養基準を定めるものではありません。

## 2026-12-18: ハッカソン向け解析応答

`dish_confidence`と`ingredients[].confidence`を公開応答から削除しました。ML内部の存在スコア・B→C契約は維持し、サーバーで信頼度を取り除きます。`dish_name`は常に初期名「食事」で、利用者が端末で変更できます。[対応・検証](../hackathon-server.md)を参照してください。

# 標準料理マスター（C06）

[catalog.json](catalog.json)の11品を、C05で1人前の栄養・材料費へ再計算します。版は`recipes-standard-v1-2026-12-15`、外部URLの確認日は2026-12-15です。分量は本プロジェクトで作成した計算用の標準構成です。リンク先の配合・調味料・完成済み栄養表示を取り込んだものではありません。外部URLは調理参考として案内し、本文・画像は保存しません。

## 定義と重量

- `materials`: 内部`price:*`材料の名前・食品番号・食品名・direct/approximate・理由。既存材料の種類/状態と成分表の食品名を照合してから、栄養用対応を登録します。ML55材料の対応は変更しません。
- `recipes`: 安定した料理ID、名前、仕上がり可食部重量、重量の説明、外部URL、計算条件、構成材料です。
- `ingredients[].weight_g`: 宣言した材料状態の可食部g。購入重量ではありません。`prepared`は食べる状態、`raw_input`は投入時の状態です。
- `serving_weight_g`: 1人前の標準仕上がり重量。投入量の和とは独立です。加水/蒸発を含む全体歩留まりで材料量を一律に再換算しません。

焼いた肉・ゆで野菜・炊いた米は、その状態の成分表を使います。価格はC04の加工経路を逆にたどって購入重量へ戻します。スクランブルエッグは生卵・塩・バターの投入成分を合算し、加熱損失は未補正です。油・バター・調味料は記載量の全量を消費する仮定です。塩ゆでブロッコリーの塩は、ゆで湯全量でなく食べる部分の標準残留量0.2gです。いもには電子レンジ加熱食品/歩留まり、さけには代表魚種の成分/焼き歩留まりを使う近似を明記しています。

これらは料理ごとの標準仮定です。写真内の同名ML材料を、この配合だと断定する根拠にはしません。MLの`scrambled_eggs`や`roasted_potatoes`への配合適用、ピザ・ドレッシング等の追加構成、余剰卵黄等を料理間で共用する費用按分は[後続作業](../../../docs/owners/C-internal.md)です。

## 初期11品と調理参考URL

価格は2026年10月の統計・2026-12-15基準による参考材料費です。地域・品種・購入商品による差を含む代理推定で、利用者の実費ではありません。

| 料理ID | 名称 | 1人前g | 参考円 | 調理参考 |
| --- | --- | ---: | ---: | --- |
| `rice_white` | ごはん | 150 | 51 | [キッコーマン](https://www.kikkoman.co.jp/homecook/basic/rice/rice.html) |
| `rice_brown` | 玄米ごはん | 150 | 38 | [キッコーマン](https://www.kikkoman.co.jp/homecook/basic/rice/brown_rice.html) |
| `broccoli_salt` | ブロッコリーの塩ゆで | 80.2 | 99 | [キッコーマン](https://www.kikkoman.co.jp/homecook/tsushin/tips0025/) |
| `chicken_thigh_salt` | 鶏もも肉の塩焼き | 100.5 | 266 | [ハーマン調理ガイド p.49](https://www2.harman.co.jp/downloads/file/0/0/547/refPDF/DW36G7WAV5STD.pdf#page=49) |
| `chicken_breast_saute` | 鶏むね肉のソテー | 103.5 | 186 | [Repro](https://recipe.repro.jp/recipe/167) |
| `salmon_salt` | 鮭の塩焼き | 80.4 | 293 | [BSフジ 植野食堂](https://www.youtube.com/watch?v=XJgC9brSv9s) |
| `warm_vegetables` | 温野菜のサラダ | 133.3 | 177 | [キッコーマン](https://www.kikkoman.co.jp/homecook/search/recipe/00003672/) |
| `tomato_cucumber` | トマトときゅうりのサラダ | 123.3 | 126 | [カゴメ](https://www.kagome.co.jp/products/recipe/15187/) |
| `scrambled_eggs` | スクランブルエッグ | 95 | 71 | [エスビー食品](https://www.sbfoods.co.jp/recipe/detail/03197.html) |
| `roasted_potatoes` | ローストポテト | 125.5 | 73 | [エスビー食品](https://www.sbfoods.co.jp/recipe/detail/05932.html) |
| `tofu_tomato` | 豆腐とトマトのサラダ | 183.3 | 119 | [札幌市](https://www.city.sapporo.jp/minami/s282/84507.html) |

栄養は「日本食品標準成分表（八訂）増補2023年から出典」。食品番号16件を料理材料の状態と個別に照合しています。塩・なたね油・バターの価格は、既存の小売物価統計の食塩1611（128円/1kg）、食用油1601（442円/900g）、バター1321（623円/200g）から取り込みます。成分表・統計の取得版/ハッシュ/利用条件と加工経路は[材料の出典記録](../materials/README.md)を参照してください。

## 生成・再計算

`server-side/`でDB初期化→資料取得→食品取込→材料/価格取込を済ませて実行します。前段の手順は[サーバーREADME](../../README.md)にあります。

```bash
uv run --locked python scripts/rebuild_recipes.py \
  --db data/food_master.db --as-of 2026-12-15 --require-complete
```

`--catalog`で別の定義JSON、`--db`で既存DBを指定できます。相対パスは実行ディレクトリ基準です。既定のカタログパスはスクリプトの配置場所から解決します。`--as-of`は価格の未来日/経過日数の判定日で、省略時は日本時間の今日です。

料理・材料重複、不明材料、非正重量、不正URL、材料状態/食品名の不一致は失敗します。DB version 1・9テーブルを維持し、1回の再計算を1トランザクションで確定します。初回に独自の既存料理とIDが衝突した場合は上書きしません。管理対象IDを`dataset_metadata`へ記録し、カタログから外した料理は無効化、独自料理は保持します。

C05の価格状態が`estimated`の料理だけを有効化します。新規料理の価格不明時は行を作らず、既存料理は以前の完全値を保持して無効化します。部分/未知価格を0円で補いません。既知の0円は有効です。既定では無効料理の理由もレポートに出して完了し、`--require-complete`指定時は無効料理が1品でもあれば全更新を戻します。

成分値が欠ける寄与を含む栄養項目は、`recipe_nutrition`でNULLにします。既知分・部分項目・警告は`nutrition_source`のJSONへ記録し、価格を計算できる限り料理自体は有効です。初期11品では米2品の栄養は`estimated`、他9品は食塩のビタミンE欠損で`partial`（`vitamin_e_mg: null`）です。推薦C09ではNULLを0点/0摂取量へ変換しない方針を実装してください。

計算条件、カタログ版/ハッシュ、出典パス、基準日、元URL、材料の状態と重量、食品番号、入力マスターの識別値を`recipe_nutrition.nutrition_source`へ保存します。価格確認日は構成材料の最も古い確認日です。原資料更新は全料理、材料/価格更新は関連料理を無効にするため、取込後は必ず再計算します。

## 料理詳細API

`GET /api/v1/recipes/rice_white`で、1人前の基本6項目と材料一覧・計算上の注記を返します。AndroidのデモIDはAPIのIDとは別です。表示する栄養のNULLは欠損表示にし、`raw_input`を含む材料量を完成重量の内訳として合算しないでください。AによるDTO/画面/外部ブラウザ接続は後続です。

有効料理は200、無効/未知IDは404 `RECIPE_NOT_FOUND`、DB未準備/破損/再計算前の入力変更検出は503 `DATABASE_NOT_READY`です。GETはDBを読取専用で開き、再計算・外部URLの取得・ML読込は行いません。共通CSVから投入した従来料理も基本6項目を返し、状態情報がない場合は材料一覧`[]`・注記`null`とします。

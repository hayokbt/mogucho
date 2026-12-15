# 標準料理マスター（価格廃止後の設計）

[catalog.json](catalog.json)の標準11品・版`recipes-standard-v1-2026-12-15`・参照URL確認日2026-12-15を維持します。[価格・予算廃止](../../../docs/price-budget-removal.md)の今回は文書のみで、カタログ/再計算コードにはまだ価格取込への依存があります。第3段階で栄養だけを再計算する方式へ変更します。

分量は本プロジェクト独自の計算用標準値です。外部URLは調理参考で、リンク先の配合・完成済み栄養値の再現ではありません。本文/画像は保存しません。

## 定義と重量（継続）

`materials`は内部材料ID・表示名・照合用の材料名/食品番号/食品名・direct/approximate・理由です。価格JSONから作られる現内部材料のうち、栄養に必要な16材料を独立して登録できるようにします。既存ID/状態を維持し、ML55ラベルへ追加しません。

`recipes`は料理ID・名称・仕上がり可食部重量/説明・URL・計算注記・材料構成です。`ingredients[].weight_g`は各材料の宣言状態の可食部gで、`prepared`は食べる状態、`raw_input`は投入時です。購入重量ではありません。投入量合計を仕上がり重量へ一律正規化しません。

焼いた肉・ゆで野菜・炊いた米はその状態の成分表を使います。卵料理は生卵・塩・バターの投入成分を合算し、加熱損失未補正を注記します。油等は記載量を消費する標準仮定、塩ゆでブロッコリーの塩0.2gは食べる部分の標準残留量です。いもの電子レンジ加熱食品、さけの代表魚種等の近似も明記します。

この配合を、写真内の同名ML材料へ自動適用しません。ピザ/葉菜/ドレッシング等の栄養配合を追加する場合は種類/状態を別途確認します。料理間の費用按分やML材料の価格補完は廃止します。

## 維持する11品と参考URL

| 料理ID | 名称 | 1人前g | 調理参考 |
| --- | --- | ---: | --- |
| `rice_white` | ごはん | 150 | [キッコーマン](https://www.kikkoman.co.jp/homecook/basic/rice/rice.html) |
| `rice_brown` | 玄米ごはん | 150 | [キッコーマン](https://www.kikkoman.co.jp/homecook/basic/rice/brown_rice.html) |
| `broccoli_salt` | ブロッコリーの塩ゆで | 80.2 | [キッコーマン](https://www.kikkoman.co.jp/homecook/tsushin/tips0025/) |
| `chicken_thigh_salt` | 鶏もも肉の塩焼き | 100.5 | [ハーマン調理ガイド p.49](https://www2.harman.co.jp/downloads/file/0/0/547/refPDF/DW36G7WAV5STD.pdf#page=49) |
| `chicken_breast_saute` | 鶏むね肉のソテー | 103.5 | [Repro](https://recipe.repro.jp/recipe/167) |
| `salmon_salt` | 鮭の塩焼き | 80.4 | [BSフジ 植野食堂](https://www.youtube.com/watch?v=XJgC9brSv9s) |
| `warm_vegetables` | 温野菜のサラダ | 133.3 | [キッコーマン](https://www.kikkoman.co.jp/homecook/search/recipe/00003672/) |
| `tomato_cucumber` | トマトときゅうりのサラダ | 123.3 | [カゴメ](https://www.kagome.co.jp/products/recipe/15187/) |
| `scrambled_eggs` | スクランブルエッグ | 95 | [エスビー食品](https://www.sbfoods.co.jp/recipe/detail/03197.html) |
| `roasted_potatoes` | ローストポテト | 125.5 | [エスビー食品](https://www.sbfoods.co.jp/recipe/detail/05932.html) |
| `tofu_tomato` | 豆腐とトマトのサラダ | 183.3 | [札幌市](https://www.city.sapporo.jp/minami/s282/84507.html) |

栄養は「日本食品標準成分表（八訂）増補2023年から出典」。食品番号16件を状態と個別照合します。取得版・ハッシュ・利用条件は[材料記録](../materials/README.md)を参照してください。

## 再計算・有効化（変更後・未実装）

食品/材料の登録後、栄養を再計算します。単価資料/価格行・価格の完全性を必要としません。構成/状態/栄養キャッシュを検証し、全栄養不明の料理は推薦候補から除外します。成分の欠損寄与がある項目はNULLにし、既知分・部分項目・栄養の警告を監査JSONへ保存します。欠損を0として評価しません。

初期11品は旧成分計算でも米2品がestimated、他9品が食塩のビタミンE欠損でpartialでした。この栄養欠損は価格廃止で解決するものではありません。再計算後に結果を改めて検証します。

カタログから外した管理対象料理の無効化、独自料理の保持/ID衝突拒否、1トランザクションと途中失敗ロールバックを維持します。カタログ版/ハッシュ・出典パス・確認日・重量/状態・食品/成分の識別値を記録します。単価/価格経路は識別値や監査記録から除き、旧キャッシュは再計算します。食品/材料更新後の無効化・GETでの更新検出も維持します。

現行`scripts/rebuild_recipes.py`は価格を計算し、価格専用`--require-complete`も残っています。第3段階でこの依存とオプションを削除し、栄養完全性へ意味を流用しません。価格なしCLIの実行手順はまだありません。現行手順は[サーバーREADME](../../README.md)で改修前用と明示しています。

## 料理詳細API

新契約では基本5項目（ID・名称・1人前重量・栄養・URL）と任意の材料一覧/計算注記を返し、価格を返しません。Androidは原料重量と完成重量を混同せず、nullを欠損表示にします。DTO/画面/外部ブラウザの接続は後続です。現コードの応答にはまだprice_yenがあります。

GETは読取専用で、再計算/外部取得/ML読込を行いません。未登録/無効IDは404、DB/栄養キャッシュ未準備は503を継続します。旧CSV由来で材料状態の詳細がない料理は、材料一覧[]・注記nullを継続できます。移行/新規生成の条件は[データ契約](../../../docs/contracts/data.md)を参照してください。

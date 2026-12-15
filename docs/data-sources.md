# データ・出典・ライセンス台帳

取得済みのデータは以下の記録に従います。Cは2026-12-15に公式の成分表・価格統計6資料を取得し、食品・価格を取り込みました。原資料のURL・版・SHA-256・加工内容は[材料出典記録](../server-side/seed/materials/README.md)と[sources.json](../server-side/seed/materials/sources.json)に保存しています。

| 対象 | 用途 / 担当 | 資料が指定する出典・条件 | 取得状況 |
| --- | --- | --- | --- |
| Nutrition5k | 学習・内部評価 / B | [公式](https://github.com/google-research-datasets/Nutrition5k)、資料記載CC BY 4.0 | 取得済み（2026-12-07、真上RGB 3490枚・メタデータ・公式分割。2026-12-10、train・unusedの皿の側面動画から写真を切り出し。下記記録） |
| GT_Mensa_2025 | 最終外部評価専用 / B | [公式](https://github.com/Metabolic-Intelligence-Lab/vlm-food-benchmark)、資料記載データCC BY 4.0・コードMIT | 取得済み（2026-12-10、正解表と写真200枚。下記記録） |
| 確認用の料理写真（Wikimedia Commons） | 撮り方の違う写真での確認だけ（学習・閾値調整に使わない） / B | 写真ごとの自由ライセンス（CC BY・CC BY-SA・CC0 など。`ml/data/web_photos/sources.csv`） | 取得済み（2026-12-11、42枚。下記記録） |
| 日本食品標準成分表（八訂）増補2023年 | 栄養計算・単一材料の加工歩留まり / C | [文科省](https://www.mext.go.jp/a_menu/syokuhinseibun/mext_00001.html)、2026-03-27訂正済み本表・正誤表・電子書籍 | 2026-12-15取得。2,538食品・19成分、関連114訂正値を照合。表12の歩留まり、卵白分離割合等も出典付きで利用 |
| 日本人の食事摂取基準2025年版 | 個人別目標・Android同梱 / A | [厚労省](https://www.mhlw.go.jp/stf/newpage_44138.html) | 成人のエネルギー・たんぱく質を同梱済み。範囲・原資料は[assetsの記録](../device-side/app/src/main/assets/README.md)、保存先は`device-side/app/src/main/assets/dietary_reference_2025.json` |
| 小売物価統計調査 | 材料費 / C | 2026年10月・第1表・東京都区部、税込 | 2026-12-15取得。ML材料24件の価格に採用。購入区分・係数・代理価格の理由を記録 |
| 家計調査 | 材料費 / C | 2026年10月・第4-1表・二人以上世帯・全国、公表平均価格。2025年改定分類表で単位を照合 | 2026-12-15取得。ML材料20件の価格に採用。名称の空白/折返しと分類・結果コードの差を補正。月の支出額をそのまま単価にしない |
| 料理・外部レシピURL | 推薦用マスター・ブラウザ遷移 / C、表示A | アプリ独自の標準分量11品と調理参考URL。リンク先の分量/栄養値そのものではない。本文・画像は保存しない | 2026-12-15にURL確認・seed/再計算/詳細APIを実装。Android通信は後続 |
| 育成素材 | Androidの卵キャラクター / A | 卵料理10段階のPNG。出典・利用条件は未記録 | `device-side/app/src/main/res/drawable-nodpi/egg_level_*.png`に10枚を配置済み。レベル対応は`a_android/growth/EggCharacters.kt` |

食品成分表の出典表示は資料指定の「日本食品標準成分表（八訂）増補2023年から引用（又は出典）」を反映します。正誤表適用済みの資料へ二重適用しないよう、取得版と修正内容を記録します。

ML価格登録44件のうちローストポテト1件は油等を除いた部分価格です。ML複合料理6材料への配合適用、穀類3材料の調理歩留まり（キヌアは乾燥単価も）、オリーブの購入価格/排液条件、ヤムの種の確認は未完了です。C06で卵/いもを含む標準料理を追加しましたが、写真内の同名ML材料へ自動適用しません。代理の広い統計分類を用いた価格は、個別品種の実売価格を収集したものとは扱いません。追加出典の採用時には、数量・税込条件・加工前後重量・地域/時期・利用条件を記録します。後続作業は[担当Cメモ](owners/C-internal.md)を参照してください。

## 標準料理の作成・計算記録（C06）

2026-12-15に[料理catalog](../server-side/seed/recipes/catalog.json)を作成しました。米2品・肉/魚3品・野菜等6品の計11品で、各料理の参照URLと標準重量・材料状態・食品番号・近似理由は[料理README](../server-side/seed/recipes/README.md)にあります。参照先はキッコーマン、カゴメ、エスビー食品、ハーマン、Repro、BSフジ、札幌市です。外部URLは調理参考として案内し、分量は本プロジェクト独自の計算用標準値です。本文・画像・外部の完成済み栄養値は取り込みません。

栄養は既存の文科省資料と状態を照合した内部16材料から計算します。塩・なたね油・バターは既存の小売物価統計から追加し、内部材料は購入52+加工27=79件です。材料価格は引き続き小売物価統計・家計調査を使います。材料に欠損がある栄養項目はnull、全額計算できる参考価格だけを有効化します。原資料/価格/食品対応を更新した後は再計算が必要です。

再現手順は[サーバーREADME](../server-side/README.md)を参照してください。計算条件・カタログ版/ハッシュ・出典パス・確認日・警告は生成DBの`recipe_nutrition.nutrition_source`と`dataset_metadata`に保存します。生成DBと原資料はGit対象外です。

## 取得・加工記録テンプレート

```text
担当:
データ名・版・元URL:
取得日・保存場所:
ライセンスと利用条件の現物:
出典表示文:
加工内容・正誤表の適用状況:
対象件数・除外理由:
再取得・再生成手順:
```

学習データ・重み・生成DBは通常Gitに含めません。公開可能なseed・取得/生成スクリプト・出典記録を共有します。

## 取得記録: Nutrition5k（B）

```text
担当: B
データ名・版・元URL: Nutrition5k（Google Research）。公開GCSバケット gs://nutrition5k_dataset/nutrition5k_dataset/
  （HTTPS: https://storage.googleapis.com/nutrition5k_dataset/nutrition5k_dataset/ ）。認証不要
取得日・保存場所: 2026-12-07、Bの学習PC（Windows）の ml/data/nutrition5k/（Git対象外）
取得範囲: metadata/（dish_metadata_cafe1/2.csv、ingredients_metadata.csv）、dish_ids/（splits含む）、README、
  imagery/realsense_overhead/*/rgb.png のみ（3490枚・約1.45GB）。深度画像は取得しない。側面動画は下の「側面動画のコマ」の記録
ライセンスと利用条件の現物: 公式リポジトリのREADMEでCC BY 4.0を確認すること（資料記載どおり）
出典表示文: Thames et al., "Nutrition5k: Towards Automatic Nutritional Understanding of Generic Food", CVPR 2021. CC BY 4.0
加工内容: ②データ整理（2026-12-08、ml/scripts/prepare_nutrition5k.py、seed=42で何度実行しても同じ結果）。
  増分スキャン（撮影間隔10分以内で材料が包含関係）をグループにまとめた（1198グループ）。公式分割でも49グループがtrain/testにまたがるため、testと同じグループのtrain 179皿を除外。valはtrainからグループ単位で約1割を分離。
  対象材料 = valを除いたtrainで50皿以上に出て、1皿あたり重さの中央値5g以上の55種（train総重量の81%）。
  材料IDは英語名を小文字・アンダースコアにした文字列（例: spinach_raw）。一覧は ml/labels/ingredients_v1.csv。
  正解表 ml/data/processed/nutrition5k_v1/dishes.csv（1行=1皿: 材料55種の重さg・その他の重さg・総重量g）。
  整理後: train 2316 / val 259 / test 507（公式のまま）/ 除外180（testと同じグループ179、総重量3051g 1）/ 未使用228（Cafe2）
対象件数・除外理由: 画像とメタデータが揃う皿 3490（欠損・破損画像 0）。
  公式rgb分割との照合: train 2755 / test 507 / 分割外 228（Cafe2。論文でも未使用）。
  材料241種類（10皿以上163、50皿以上100、100皿以上72）。総重量 1〜3051g（5g未満2皿、1500g超1皿）
再取得・再生成手順: ml/ で `uv run scripts/download_nutrition5k.py`（中断しても再実行で再開）、
  点検は `uv run scripts/check_nutrition5k.py`（ml/data/nutrition5k/ingredient_counts.csv を出力）
  整理は `uv run scripts/prepare_nutrition5k.py`
```

## 取得記録: Nutrition5k 側面動画のコマ（B）

```text
担当: B
データ名・版・元URL: Nutrition5k の imagery/side_angles/<dish_id>/camera_[A-D].h264（上と同じ公開GCSバケット）
取得日・保存場所: 2026-12-10、Bの学習PCの ml/data/nutrition5k/side_frames/（Git対象外）
取得範囲: ②で train・unused にした皿だけ（val・test・除外の皿は使わない）。1皿につきカメラ4本 × 2コマ
ライセンスと利用条件・出典表示文: Nutrition5k と同じ（CC BY 4.0、Thames et al., CVPR 2021）
加工内容: 動画からコマを切り出し、横長(16:9)の中央を 4:3 に切って 640x480 の jpg で保存。動画は保存しない（DL 約70GB、残すのは写真だけ）
対象件数・除外理由: 2418皿・18370枚（126皿は動画なし）。index.csv に dish_id と写真の場所
再取得・再生成手順: ml/ で `uv run scripts/download_side_frames.py`（imageio-ffmpeg を使う。再実行で再開）
用途: v1.1.0 の学習で、50%の確率で真上の写真の代わりに使う（正解は同じ皿の材料・重さ）
```

## 取得記録: GT_Mensa_2025（B）

```text
担当: B
データ名・版・元URL: GT_Mensa_2025（https://github.com/Metabolic-Intelligence-Lab/vlm-food-benchmark の main）
取得日・保存場所: 2026-12-10、Bの学習PCの ml/data/gt_mensa/（Git対象外）
取得範囲: 正解表 labels_flat.csv と写真200枚（resized_images、約20MB）とデータのライセンス。
  元のリポジトリは名前に「:」の入ったファイルがあり Windows で git clone できないため、必要なファイルだけを取る
ライセンスと利用条件の現物: データ CC BY 4.0・コード MIT（リポジトリの LICENSE）
出典表示文: Marchetti et al., Nutrients 2026（GT_Mensa_2025）. CC BY 4.0
加工内容: 料理単位の正解を、55材料に1対1で対応づけられるものだけ対応表 ml/labels/gt_mensa_mapping.csv で材料IDにする
対象件数・除外理由: 写真200枚・料理870品。対応づけたのは135品（重さを比べるのは115品）。
  パスタ・スープ・パン・ヨーグルト・飲み物など、55材料に対応しない料理は比べない
再取得・再生成手順: ml/ で `uv run scripts/download_gt_mensa.py`、評価は `uv run scripts/evaluate_gt_mensa.py --model-dir <モデル一式> --cpu`
用途: 最終外部評価専用。学習・閾値調整・版の選択には使わない（v1.1.0 は版を決めた後に1回だけ評価）
```

## 取得記録: 確認用の料理写真（Wikimedia Commons）（B）

```text
担当: B
データ名・版・元URL: Wikimedia Commons の料理写真42枚（写真ごとの URL・ライセンス・元のページは ml/data/web_photos/sources.csv）
取得日・保存場所: 2026-12-11、Bの学習PCの ml/data/web_photos/（Git対象外）。幅960pxの縮小画像
ライセンスと利用条件の現物: 写真ごとに CC BY・CC BY-SA・CC0 など（各写真の Commons のページ）
出典表示文: 発表などで写真を見せるときは、元のページにある作者名とライセンスを写真ごとに表示する
加工内容: なし。正解（写っている55材料）は40枚に目で付けた（ml/data/web_photos/labels.csv、重さの正解はない）
対象件数・除外理由: 42枚（正解を付けられなかった2枚は採点に使わない）
再取得・再生成手順: ml/ で `uv run scripts/download_web_photos.py`
用途: Nutrition5k と撮り方の違うふつうの食事写真で、モデルを比べるだけ。学習・閾値調整には使わない
```

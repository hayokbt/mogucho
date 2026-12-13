# データ・出典・ライセンス台帳

資料で採用されている出典と、今後の取得記録を分けています。取得済みのデータは以下の記録に従います。今回の資料更新に伴う追加のデータ取得・学習・食品取込は行っていません。利用時に担当者が取得版・利用条件・変更表示を確認して埋めます。

| 対象 | 用途 / 担当 | 資料が指定する出典・条件 | 取得状況 |
| --- | --- | --- | --- |
| Nutrition5k | 学習・内部評価 / B | [公式](https://github.com/google-research-datasets/Nutrition5k)、資料記載CC BY 4.0 | 取得済み（2026-12-07、真上RGB 3490枚・メタデータ・公式分割。下記記録） |
| GT_Mensa_2025 | 最終外部評価専用 / B | [公式](https://github.com/Metabolic-Intelligence-Lab/vlm-food-benchmark)、資料記載データCC BY 4.0・コードMIT | 未取得 |
| 日本食品標準成分表（八訂）増補2023年 | 栄養計算 / C | [文科省](https://www.mext.go.jp/a_menu/syokuhinseibun/mext_00001.html)、2026-03-27付正誤表を反映 | 未取得 |
| 日本人の食事摂取基準2025年版 | 個人別目標・Android同梱 / A | [厚労省](https://www.mhlw.go.jp/stf/newpage_44138.html) | 成人のエネルギー・たんぱく質を同梱済み。範囲・原資料は[assetsの記録](../device-side/app/src/main/assets/README.md)、保存先は`device-side/app/src/main/assets/dietary_reference_2025.json` |
| 材料価格 | 材料費・推薦 / C | 小売物価統計等は候補。地域・時期・税込条件等は未決 | 未収集 |
| 料理・外部レシピURL | 推薦・ブラウザ遷移 / C、表示A | 採用料理・URL・1人前構成は未決。本文・画像を無断転載しない | 未整備 |
| 育成素材 | Androidの卵キャラクター / A | 卵料理10段階のPNG。出典・利用条件は未記録 | `device-side/app/src/main/res/drawable-nodpi/egg_level_*.png`に10枚を配置済み。レベル対応は`a_android/growth/EggCharacters.kt` |

食品成分表の出典表示は資料指定の「日本食品標準成分表（八訂）増補2023年から引用（又は出典）」を反映します。正誤表適用済みの資料へ二重適用しないよう、取得版と修正内容を記録します。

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
  imagery/realsense_overhead/*/rgb.png のみ（3490枚・約1.45GB）。深度画像・側面動画（side_angles）は取得しない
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
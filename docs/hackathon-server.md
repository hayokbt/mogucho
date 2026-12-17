# ハッカソン向けサーバー対応（2026-12-18）

作業ブランチ: `c/hackathon-completion`。MLのソース・設定・重み・出力契約は変更しません。

## 料理名・信頼度

解析APIの`dish_name`は初期名「食事」です。料理名分類器を前提にせず、Androidで保存前・保存後に利用者が変更します。

Android向け応答から`dish_confidence`と材料の`confidence`を削除しました。ML内部では存在スコアが材料選択と重量推定に必要なため、B→Cの6項目契約・検証は維持します。栄養計算は材料IDと重量を使用します。新しい解析応答は`examples/contracts.json`を参照してください。

## 栄養対応

55材料をすべて対応付けました。魚・ミックスリーフ・ヤムは代表食品、ピザ類・シーザーサラダ・ローストポテト・調理済み穀粒は独自の固定配合による概算です。2026-12-18のユーザー方針により、以前の「不確定な材料は対応しない」方針を変更しました。

配合は`seed/materials/catalog.json`の`components`に完成品100g当たりの原食品gを記録します。100gとの差は吸水分です。例: キヌアは玄穀35g＋吸水分65g、ローストポテトは蒸しじゃがいも95g＋なたね油5g。ピザ生地の加熱損失などは補正しません。原食品名/番号を検証し、`hackathon:*`食品を取込時に生成します。すべて`approximate`と注記で概算を示し、原食品の欠損はNULLのままです。

食品取込後に材料を再取込し、料理を再計算します。

```bash
cd server-side
uv run --locked python scripts/init_db.py
uv run --locked python scripts/import_foods.py --source-dir data/sources
uv run --locked python scripts/import_materials.py --labels ../ml/labels/ingredients_v1.csv
uv run --locked python scripts/rebuild_recipes.py
```

既存v1のDBは先に`migrate_db.py --db <DB>`で明示移行してください。DBを上書きして初期化しないでください。

## 検証

254テスト成功（既存のStarlette非推奨警告1件）。新規テストは配合/吸水の重量換算、元成分更新、欠損維持、失敗時ロールバックです。

既存の公式2資料から作業用DBを新規生成し、元の2,538食品＋概算7食品、55材料/55食品対応、標準11品の有効化とDB準備完了を確認しました。ユーザーの既存DBは変更していません。

MLは既存の`check_env.py`と`try_predict.py --dummy --cpu`を、既存サーバー仮想環境＋`PYTHONPATH=../ml/src`で実行しました。CPUのforwardとダミーの契約/総重量整合を確認しました。実モデル3ファイルはこのPCにないため、実モデル復元と実写真の成功は未確認です。MLの変更はIssueで依頼します。

実食品DBでhealthのdatabase_ready=true、推薦HTTP200・3候補、候補内の全料理詳細HTTP200、55材料一括の手書き重量による栄養計算を確認しました。モデル未配置のhealthはdegraded/model_loaded=falseです。

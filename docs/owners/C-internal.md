# 担当C: 内部処理・バックエンド・DBの作業メモ

担当者名: 未設定（役割記号C）

## サーバー側の実装場所

`server-side/`全体を担当します。`app/api/`は4API、`schemas/`はPydanticと共通エラー、`services/`は推論アダプター・栄養・価格・推薦、`database/`はsqlite3・検索・9テーブルDDLです。

`scripts/init_db.py`・`import_foods.py`・`rebuild_recipes.py`へ生成処理、`seed/`へ共有マスターを作ります。モデルは`models/`、生成DBは`data/food_master.db`へ配置する基本案です。現段階の実装はhealthのみです。

## Android側の実装場所

`device-side/app/src/main/java/com/example/device_side/c_internal/`を担当します。

| 場所 | 作るもの |
| --- | --- |
| `data/local/MealDatabase.kt`、`entity/Entities.kt`、`dao/Daos.kt` | Roomの7テーブル・制約・DAO・トランザクション・SQL集計 |
| `data/settings/AppSettings.kt` | DataStoreの接続先・テーマ等 |
| `data/repository/MealRepository.kt` | 履歴保存・編集・削除・プロフィール・予算の呼び出し口 |
| `domain/DietaryReference.kt` | プロフィール別の栄養基準 |
| `domain/NutritionSummary.kt` | 端末内の日別栄養集計 |
| `domain/BudgetSummary.kt` | 実費・予算・残日数の集計 |
| `domain/ExperienceEvents.kt` | 重複付与防止・保存/取消 |
| `app/src/main/assets/` | 食事摂取基準2025の同梱データ |

## 詳細設計の記入欄

- 食品番号対応・調理状態・微量/欠損/丸め・部分値: 未決
- 栄養基準の対象年齢・指標・妊娠授乳・対応外: 未決
- 価格の地域・税込条件・出典・換算係数・更新: 未決
- 週月予算の優先順位・残日数: 未決
- 料理数・構成・外部URL・再計算: 未決
- 推薦の評価関数・探索・同点・欠損: 未決
- Pydantic/Room/DDL詳細・初期化・マイグレーション: 未決
- モデル起動失敗・ログ・同時実行・タイムアウト: 未決
- Aの育成イベント・編集削除・取消とトランザクション: 未決

## 受け渡しと確認

Bからモデルと材料IDを受け取り、CPU復元・ラベルとDBの整合性を確認します。AへAPI JSONとエラー例、Kotlin呼び出し口、マスター生成・ローカル起動手順を提供します。

実費だけを予算から差し引き、推定材料費・推薦価格と混同しません。未知の栄養・価格を0にせず、予算超過や価格不明の料理を推薦しません。個人データ・画像はサーバーに永続保存しません。

合意事項・生成手順・成果物リンク: 未記入。単体・DB・API検証結果は[テスト記録](../testing.md)へ。

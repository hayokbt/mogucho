# 担当A: Android・UI・育成の作業メモ

担当者名: 未設定（役割記号A）。役割分担v1.2により、端末内の保存・設定・計算もAが担当します。

## 実装場所

`device-side/app/src/main/java/com/example/device_side/a_android/`を中心に実装します。入口`MainActivity.kt`、既存`ui/theme/`、`res/`、`app/src/main/assets/`もAの担当です。旧`c_internal/`の未実装ファイルは`a_android/data/`・`domain/`へ移しています。

| 場所 | 作るもの・現在の状態 |
| --- | --- |
| `ui/ScaffoldScreen.kt`、`MealScreens.kt`、`MealDesignTheme.kt`、`MealIllustration.kt` | 6画面のUIデモ・テーマ・サンプル食事イラストを実装済み。詳細は[デザイン進捗](../android-design.md) |
| `ui/FeatureScreens.kt` | 栄養分析・食費予算・履歴・プロフィール・推薦・育成などの実装予定メモ |
| `navigation/AppNavigation.kt` | 本機能用の画面遷移・戻る操作 |
| `camera/MealCamera.kt` | CameraX・権限・向き・圧縮・写真管理 |
| `network/ApiClient.kt` | Retrofit/OkHttp・DTO・4API・画像multipart・失敗と再試行・LAN許可 |
| `state/FeatureViewModels.kt` | ViewModel/StateFlow・非同期・取消・オフライン表示 |
| `data/local/MealDatabase.kt`、`entity/Entities.kt`、`dao/Daos.kt` | Roomの7テーブル・制約・DAO・トランザクション・SQL集計 |
| `data/settings/AppSettings.kt` | DataStoreの接続先・初回設定・テーマ等 |
| `data/repository/MealRepository.kt` | 履歴保存・編集・削除・プロフィール・予算の操作 |
| `domain/DietaryReference.kt`、`NutritionSummary.kt`、`BudgetSummary.kt` | 個人別目標・日別栄養集計・実費/予算/残日数の計算 |
| `growth/CharacterGrowth.kt`、`domain/ExperienceEvents.kt` | 素材・成長条件・経験値・レベル・演出・重複防止・保存/取消 |
| `links/RecipeLink.kt` | 外部ブラウザ遷移 |
| `app/src/main/assets/` | Aが取得・加工する食事摂取基準2025の同梱データ |

UIデモ以外は実装予定のコメントのみです。実際の撮影・API通信・DB保存・計算・育成との接続は今後行います。

## 詳細設計の記入欄

- 画面一覧・遷移・ワイヤーフレーム: 一部実装済み（ホーム・撮影・写真確認・解析中・結果・失敗のUIデモ）。残りの画面と本機能の状態管理は未決
- UI状態・入力条件・取消・失敗表示: デモに一部あり。本機能の条件は未決
- 撮影形式・圧縮・向き・保存/削除方針、通信タイムアウト・再試行・オフライン: 未決
- Room Entity・DAO・Repository、初期化・移行・履歴の保存/編集/削除: 未決
- 栄養基準の対象年齢・指標・妊娠授乳・対応外、同梱データ形式: 未決
- 栄養集計の欠損/部分値、日本時間の週月集計、予算優先順位・残日数: 未決
- 育成素材の出典・経験値・成長条件、イベント一覧・重複・編集削除時の取消: 未決

## 受け渡しと確認

- CからAPI仕様・JSON/エラー例・マスター準備・ローカル起動手順を受け取る。
- CとDTO、単位、null、部分計算、実費と推定材料費の表示を合わせる。
- Aが算出した栄養目標・摂取量・予算を推薦APIへ送る。個人別基準・端末内集計はAの責任で実装する。
- 端末の保存・計算はRepositoryやdomainへ分離し、UIに重複実装しない。食事・栄養・材料・経験値を同一トランザクションで扱う。
- UIデモの固定値・イラストはサンプルと明示し、実撮影・実推論・保存の検証と区別する。
- UI・通信失敗・オフライン・権限・端末DB・計算・実機を確認し、APKと操作手順を共有する。

合意事項・成果物リンク: 未記入。検証結果は[テスト記録](../testing.md)へ。

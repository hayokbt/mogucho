# 担当A: Android・UI・育成の作業メモ

担当者名: 未設定（役割記号A）

## 実装場所

`device-side/app/src/main/java/com/example/device_side/a_android/`を中心に実装します。入口`MainActivity.kt`、既存`ui/theme/`、`res/`もAの担当です。

| 場所 | 作るもの |
| --- | --- |
| `ui/FeatureScreens.kt` | ホーム・撮影解析・結果記録・栄養分析・食費予算・履歴・プロフィール・推薦・育成。必要に応じて分割 |
| `navigation/AppNavigation.kt` | 画面遷移・戻る操作 |
| `camera/MealCamera.kt` | CameraX・権限・向き・圧縮・写真管理 |
| `network/ApiClient.kt` | Retrofit/OkHttp・DTO・4API・画像multipart・失敗と再試行・LAN許可 |
| `state/FeatureViewModels.kt` | ViewModel/StateFlow・非同期・取消・オフライン表示 |
| `growth/CharacterGrowth.kt` | 素材・成長条件・経験値・レベル・演出 |
| `links/RecipeLink.kt` | 外部ブラウザ遷移 |

起動表示`ui/ScaffoldScreen.kt`だけ実装済みです。それ以外はコメントのみです。

## 詳細設計の記入欄

- 画面一覧・遷移・ワイヤーフレーム: 未決
- UI状態・入力条件・取消・失敗表示: 未決
- 撮影形式・圧縮・向き・保存/削除方針: 未決
- タイムアウト・再試行・オフライン: 未決
- 育成素材の出典・経験値・成長条件: 未決
- Cに渡すイベント一覧・重複・編集削除時の取消: 未決

## 受け渡しと確認

- CからAPI仕様、Repository/DAO、個人別基準・予算/栄養集計の呼び出し口を受け取る。
- CとDTO、単位、null、部分計算、実費と推定材料費の表示を合わせる。
- AがUIと育成ルールを作り、Cの保存・集計を呼び出す。同じ計算を画面へ再実装しない。
- モックを追加した場合はダミーと表示し、実推論確認と区別する。
- 画面・通信失敗・オフライン・権限・実機を確認し、APKと操作手順を共有する。

合意事項・成果物リンク: 未記入。検証結果は[テスト記録](../testing.md)へ。

# 担当A: Android・UI・育成の作業メモ

担当者名: 未設定（役割記号A）。役割分担v1.2によりAndroid全般を担当します。更新日: 2026-12-13。

## 実装場所と進捗

`device-side/app/src/main/java/com/example/device_side/a_android/`を中心に実装します。`MainActivity.kt`、`ui/theme/`、`res/`、`app/src/main/assets/`もAの担当です。

| 場所 | 現在の状態 |
| --- | --- |
| `ui/ScaffoldScreen.kt`・`ui/MealDesignApp.kt`・`ui/screens/` | 19画面と端末内保存を接続済み。詳細は[画面・保存の進捗](../android-design.md) |
| `ui/MealComponents.kt`・`ui/LocalPresentation.kt` | 共通UI、保存データの表示、保存確認用サンプル生成 |
| `ui/MealDemoData.kt` | サンプル食事/料理の定義。履歴へ自動投入しない |
| `ui/MealDesignTheme.kt`・`ui/MealIllustration.kt`・`ui/EggCharacter.kt` | 保存設定に応じたテーマ、食事イラスト、キャラクター表示/Preview |
| `state/FeatureViewModels.kt` | `LocalViewModel`・StateFlow、保存中・読込・エラー、日付・Room・設定・摂取基準の監視を実装済み |
| `data/local/`・`data/repository/MealRepository.kt` | Room7テーブル、保存・編集・削除、重複防止・トランザクションを実装済み |
| `data/settings/AppSettings.kt` | 接続先・プロフィール登録完了・テーマのDataStore保存を実装済み |
| `domain/DietaryReference.kt`・`NutritionSummary.kt`・`BudgetSummary.kt` | 同梱基準の選択、19栄養項目の集計、日本時間の実費/予算/残日数を実装済み |
| `growth/CharacterGrowth.kt`・`domain/ExperienceEvents.kt` | 食事10XP、100XPごとの成長、編集時維持・削除時取消を実装済み |
| `growth/EggCharacters.kt`・`app/src/main/res/drawable-nodpi/` | 卵キャラクターLv.1〜10とPNG10枚の対応 |
| `app/src/main/assets/dietary_reference_2025.json` | 成人のエネルギー・たんぱく質参考値を同梱済み。対象範囲は[同梱データの説明](../../device-side/app/src/main/assets/README.md) |
| `navigation/AppNavigation.kt` | 導入予定メモ。現在の画面切替は`MealDesignApp.kt` |
| `camera/MealCamera.kt`・`network/ApiClient.kt`・`links/RecipeLink.kt` | 実撮影・API・外部レシピへの接続は未実装 |

プロフィール・予算・食事・経験値・設定は再起動後も復元します。初回の履歴は空、キャラクターはLv.1です。解析結果・推薦は固定サンプルですが、食事の保存ボタンは実データを書き込みます。

## 決定済みの端末ルール

- 食事・材料・栄養・経験値を同一トランザクションで保存し、解析ID・イベントキーの重複を防止する。
- 編集は解析値・経験値を維持し、削除では関連データとその食事のXPを取り消す。レベルはログ合計から算出する。
- 未来日の記録も履歴の前後移動・日付選択から開いて修正・削除できる。
- プロフィール編集欄は保存された身長・体重を丸めずに読み込み、未変更で再保存した場合の小数精度を保つ。
- 栄養欠損はnull、0は既知の0。部分値と既知合計を区別する。
- 日本時間、月曜開始の週、暦月、当日を含む残日数で実費を集計。1食目安は設定済み上限の最小値を使う。詳細は[データ契約](../contracts/data.md)。
- 摂取基準は成人・妊娠授乳以外のエネルギー/たんぱく質を表から選ぶ。身長・体重で補正しない。
- DBはversion 1。DDLは`device-side/app/schemas/`へ出力済み。将来の変更時にはMigrationが必要で、破壊的再生成は使用しない。

## 残りの設計・接続

- CameraX・写真管理・画像圧縮/向き・権限、APIタイムアウト・再試行・オフライン。
- APIのDTO、エラー、価格/栄養状態・警告、推薦へ渡す目標/摂取量/予算と部分値の扱いをCと合わせる。
- 推薦・料理詳細の実データ、レシピURLと外部ブラウザ。
- 育成素材の出典・利用条件、必要に応じた継続報酬・追加演出。
- DBスキーマ変更時のMigrationと既存データ保全テスト。

UIに保存・計算を重複実装せず、Repository/domainを呼び出します。APKと操作手順、[検証結果](../testing.md)を共有します。

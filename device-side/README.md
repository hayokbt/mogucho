# Android（A）

2026-12-15に[価格・予算の廃止](../docs/price-budget-removal.md)を決定しました。今回は文書だけの更新です。第2段階`a/remove-price-budget`で食費/予算関連3画面を外して16画面/4タブへ整理し、実費/価格/予算の入力・表示・保存/集計を削除します。栄養・履歴・育成を維持し、Room version 1→2で既存の食事/栄養/XP・設定を引き継ぎます。材料の手入力は必須にしません。

変更後の画面は[Android設計](../docs/android-design.md)、保存/移行は[データ契約](../docs/contracts/data.md)、担当箇所は[Aメモ](../docs/owners/A-android.md)を参照してください。第2段階中は旧価格付きサーバーとの互換性を仮定せず、価格なしの明示サンプルで確認します。

## 以下は改修前の現行コードの操作・検証記録

価格/予算が残る現実装の説明です。廃止後の仕様ではありません。ビルドコマンドは現在のコードにも利用できます。

Room・Preferences DataStoreによる端末内保存を実装しています。API通信とCameraX撮影は未接続です。撮影・解析・推薦のサンプル表示は実機能と区別しています。

## 操作

1. ホーム右上のAアイコンからプロフィールを登録します。初回は履歴・予算なし、キャラクターはLv.1です。
2. 食費 → 予算を設定し、1食・週・月の任意予算を保存します。空欄は未設定、0は0円です。
3. ホームの「サンプル解析結果を記録」で保存画面を開き、実費・食事区分・日時を入力して保存します。実際の解析結果ではないことを履歴に残します。
4. 履歴から詳細を開き、料理名・実費・区分・日時を編集、または削除できます。未来日の保存記録も前後移動や日付メニューから開けます。身長・体重はプロフィールを未変更で再保存しても小数精度を保ちます。
5. プロフィール → アプリ設定からテーマ・任意のAPI接続先を保存できます。URL保存で通信は行いません。

保存したプロフィール・予算・食事・XP・設定は再起動後も復元します。保存確認用サンプルも実費・栄養集計に含むため、不要なら履歴から削除してください。初期サンプルの自動投入はありません。

## 保存・計算のルール

- Roomの7テーブル: `user_profiles`、`meals`、`meal_ingredients`、`meal_nutrition`、`budget_settings`、`characters`、`experience_logs`。
- 食事・材料・19栄養値・経験値を同一トランザクションで保存します。解析IDと経験値イベントキーの一意性により二重記録・付与を防ぎます。
- 食事1件で10XP、100XPごとに1段階成長し、Lv.10で最終段階です。編集ではXPを再付与せず、削除時はその食事のXPを取り消します。
- 経験値はログ合計から計算し、レベルを別保存しません。画像との対応は`growth/EggCharacters.kt`です。
- 食費は入力した実費のみを集計し、推定材料費を加算しません。超過した残額は負値を表示、1日あたりの利用可能額は0を下限とします。
- 日付は日本時間、週は月曜〜日曜、月は暦月。残日数は当日を含みます。複数予算の1食目安は、1食上限・週の残額/残日数・月の残額/残日数の最小値です。
- 栄養欠損はnull、既知の0は0として保持します。集計は既知分の合計と欠損・部分計算を区別します。
- エネルギー参考値・たんぱく質推奨量は同梱の2025年版成人表を参照します。未対応年齢・妊娠授乳中は参考値を表示しません。範囲・出典は[assets/README](app/src/main/assets/README.md)を参照してください。
- DataStoreは`api_base_url`・`onboarding_completed`・`theme_mode`を保存します。通知は未実装です。
- DBは初版のversion 1で、スキーマを`app/schemas/`へ出力します。将来変更時にはMigrationを追加し、破壊的再生成はしません。

## ファイル構成

作業ルートは`app/src/main/java/com/example/device_side/a_android/`です。画面は`ui/screens/`に1画面1ファイルで配置します。

| 場所 | 内容 |
| --- | --- |
| `data/local/` | Room DB・Entity・DAO・関連データの一括監視 |
| `data/repository/MealRepository.kt` | 保存・編集・削除・重複防止・トランザクション |
| `data/settings/AppSettings.kt` | Preferences DataStoreとURL検証 |
| `domain/` | 日本時間、実費/予算集計、栄養集計、同梱基準 |
| `state/FeatureViewModels.kt` | ViewModel・StateFlow・保存中/読込/エラー状態 |
| `ui/MealDesignApp.kt` | 画面切り替えと保存データへの接続 |
| `ui/MealComponents.kt`・`LocalPresentation.kt` | 共通UI、表示変換、明示した保存確認用サンプル |
| `growth/` | ログ合計からのレベル算出・キャラクター画像対応 |
| `res/drawable-nodpi/egg_level_*.png` | Lv.1生卵〜Lv.10スフレオムレツの10枚 |

バックエンド、実撮影、レシピURLは後から接続します。`navigation/AppNavigation.kt`は本機能用ライブラリの導入予定メモのままで、現状の画面切り替えは`MealDesignApp.kt`が担当します。Cとの連携はREST APIです。

## 検証

2026-12-13、JDK21でDebugビルドと単体テスト、Android 17のMedium_Phoneエミュレーターで保存系6テストを実行し成功しました。アプリの初回ホーム表示（履歴なし・未登録・Lv.1）も確認済みです。

- `./gradlew :app:assembleDebug :app:testDebugUnitTest`
- 接続端末あり: `./gradlew :app:connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.class=com.example.device_side.LocalStorageTest`
- 単体テスト: 日本時間境界・週月集計・うるう日・予算未設定/0円・超過・Int超過合計・欠損/部分栄養・XP境界・URL検証・参考値対象外。
- 端末テスト: 同時二重保存、編集/削除とXP、子データ削除、途中失敗の全体ロールバック、DB再オープン、DataStore再生成後の復元、同梱基準読込。実ユーザーデータとは分離したテストDB・設定ファイルを使います。
- この環境ではIDEのJDK設定がjlinkを含まないJREを指していたため、検証時はJDK21を指定しています。例: `JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 ./gradlew -Dorg.gradle.java.home=/usr/lib/jvm/java-21-openjdk-amd64 :app:assembleDebug`。

[全体README](../README.md) / [API契約](../docs/contracts/api.md) / [データ契約](../docs/contracts/data.md)

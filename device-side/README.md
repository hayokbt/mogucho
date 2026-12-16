# Android（A）

2026-12-15、第2段階`a/remove-price-budget`で価格・予算・実費/食費機能を削除しました。16画面・下部4タブ（ホーム/履歴/推薦/育成）です。栄養・食事記録・プロフィール・経験値/育成・設定の端末内保存を維持します。

サーバーも第3段階で価格/予算なしのAPI型とDB version 2へ対応しました。API通信・CameraX撮影・外部レシピの実接続は未実装で、解析/推薦はサンプルです。金額や予算のダミー値は送信しません。MLのコードは変更していません。[3段階の方針](../docs/price-budget-removal.md)を参照してください。

## 操作

1. ホーム右上のAアイコンからプロフィールを登録します。初回は履歴なし・Lv.1です。
2. 「サンプル解析結果を記録」から、材料/栄養を確認し、食事区分・日時を選んで保存します。金額や材料の手入力は不要です。
3. 履歴から料理名・区分・日時を編集、または削除できます。未来日や離れた保存日も選択できます。
4. 推薦は栄養を示す固定候補です。料理を選んで材料/栄養を表示し、「今日の栄養を確認する」から集計へ移動します。実データに基づく推薦ではありません。
5. プロフィール→アプリ設定でテーマと接続先を保存できます。URL保存では通信しません。

サンプル保存は履歴・栄養集計・XPに反映し、履歴/詳細でサンプルと明示します。初期サンプルの自動投入はありません。食事10XP・100XPごとに成長・Lv.10上限を維持し、編集ではXPを増やさず、削除ではその食事のXPを取り消します。

## 端末内DBと更新時の引継ぎ

Roomの`meals.db`は端末内のデータベースです。version 2の6テーブルは`user_profiles`・`meals`・`meal_ingredients`・`meal_nutrition`・`characters`・`experience_logs`です。価格/予算テーブルや列を持ちません。サーバーへ経験値や履歴を送る処理はありません。

`data/local/MealMigrations.kt`の`MIGRATION_1_2`を本番DBビルダーへ登録しました。旧version 1から価格列と予算テーブルだけを除き、食事ID・解析ID・材料/栄養（null/0含む）・プロフィール・画像パス・モデル版・キャラクター/XPを引き継ぎます。旧警告の`PRICE_*`だけを除き、栄養/その他重量の警告を残します。読めない警告JSONは破棄しません。

子テーブルを退避してから親の食事テーブルを再構築するため、FKのCASCADE/SET NULLで履歴やXPを失いません。索引/一意制約・削除済みIDを含む自動採番の上限も保持し、失敗時はRoomの移行トランザクションで元へ戻します。データ全消去での更新は行いません。

食事/材料/栄養/XPを同一トランザクションで保存し、解析IDとイベントキーで二重保存/付与を防ぎます。日本時間の日付・未来日保存、栄養の欠損/部分値、同梱の成人エネルギー/たんぱく質参考値と対象条件は維持します。DataStoreの`api_base_url`・`onboarding_completed`・`theme_mode`も維持します。

## 構成

画面は`a_android/ui/screens/`、画面切替は`MealDesignApp.kt`、表示モデルは`LocalPresentation.kt`/`MealDemoData.kt`です。Repository/domainへ保存/集計を分離しています。旧`BudgetSummary.kt`から日付処理だけを`domain/JapaneseTime.kt`へ移し、予算処理と3つの予算画面は削除しました。

DB v1/v2のスキーマは`app/schemas/`で共有します。旧v1スキーマは移行テストの入力として残します。`network/ApiClient.kt`・`camera/MealCamera.kt`・`links/RecipeLink.kt`は未接続です。画面と契約は[Android設計](../docs/android-design.md)・[データ契約](../docs/contracts/data.md)・[API契約](../docs/contracts/api.md)を参照してください。

## ビルド・検証

Gradleの実行JDKは`gradle/gradle-daemon-jvm.properties`で21に統一しています。Android Studioはこの条件を読み込んでSyncし、ターミナルも同じ条件で実行します。`JAVA_HOME`だけではこの指定を上書きできません。個人のJDK絶対パスは共有設定に入れません。初回のJDK/依存取得にはネットワークが必要です。環境設定は[Androidのセットアップ](../docs/setup.md)を参照してください。

```bash
./gradlew :app:testDebugUnitTest :app:assembleDebug
# 端末/エミュレーター接続時
./gradlew :app:connectedDebugAndroidTest
```

2026-12-15にAndroid StudioでSyncとクリーンビルド（Debug/Release）、Lint、単体6件、Android 17のMedium_Phoneで端末21件が成功し、RunでホームとLv.1の表示も確認しました。端末テストは保存6件・既存UI回帰3件・価格なしUI4件・移行3件・入力検証4件・テンプレート1件です。旧DBからの引継ぎ/全19栄養値/XP関連・重複防止・再オープン・移行失敗ロールバックと、価格入力なしの保存/編集・16画面/4タブ・推薦から栄養確認への導線を検証しています。

新規保存では重量差0.1g、料理名/スコアの両方指定または両方null、栄養状態とnull/0の整合性を検証し、不正入力で食事やXPを作らないことを4件の端末テストへ追加しました。

再確認時、変更前の状態でもAndroid Studioのクリーンビルドは成功し、申告されたビルド失敗自体は再現しませんでした。IDE/CLIで条件がずれないよう、Gradle DaemonのJDK指定を25から21へ揃えたうえで、以下を再実行しました。

```bash
./gradlew clean :app:assembleDebug :app:assembleRelease :app:lintDebug \
  :app:testDebugUnitTest :app:connectedDebugAndroidTest
```

Android StudioのGradle実行でも同じタスクを確認しています。CLIの`./gradlew --version`ではDaemon JVM条件がJava 21であることを確認しました。

テストは専用の一時DB/設定を使い、利用者の履歴には書き込みません。エミュレーターのスナップショットは保存しません。Gradle依存のprotobuf/Unsafeの非推奨警告があります。実機・minSdk端末・実撮影・実モデル・サーバー通信は未検証です。

[全体README](../README.md) / [テスト記録](../docs/testing.md)

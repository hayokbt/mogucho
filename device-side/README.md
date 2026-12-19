# Android（A）

2026-12-19: 料理以外と判定された画像は「料理の写真ではありません」と表示し、撮り直しを案内します。登録画面へ進まず、食事・XPを作りません。材料なし・正の材料重量なしの結果も受信/画面/保存処理で拒否します。サーバーには追加の料理判定モデルが必要です。[導入・判定・検証](../docs/non-food-rejection.md)。

2026-12-19: Pixel 5a（Android 14）でLAN検出・用意済み写真の実モデル解析・写真付き保存/編集/削除・XP・推薦・ポート変更への追従を確認しました。操作の間に閉じたHTTP接続を再利用して推薦が失敗する不具合も修正しました。[実機試験の結果と再実行方法](../docs/device-test-2026-12-19.md)。実撮影は利用者指定で省略しています。

2026-12-19: このPCでモデルv1.1.0・実DBを使うサーバーAPIとDebug APKのビルドを確認しました。[同一LANでの実機試験手順](../docs/lan-device-testing.md)を参照してください。以下の「未検証」などの記述は実機試験前の記録です。

2026-12-18: `a/hackathon-completion`で料理名の初期値/編集、信頼度の削除、個人別19栄養基準、7日/30日の傾向分析、Room v3移行を実装しました。[最新の変更と手順](../docs/hackathon-android.md)を優先してください。以下のv2・成人2項目の記録は変更前の履歴です。

2026-12-15、第2段階`a/remove-price-budget`で価格・予算・実費/食費機能を削除しました。16画面・下部4タブ（ホーム/履歴/推薦/育成）です。栄養・食事記録・プロフィール・経験値/育成・設定の端末内保存を維持します。

2026-12-18、`a/android-camera-api`でCameraX撮影・4 API（health/解析/推薦/料理詳細）・外部レシピのブラウザ起動を接続しました。通常の操作は実データを使用し、通信失敗やモデル未準備でサンプルへ切り替えません。サーバー/MLのコードは変更していません。[API契約](../docs/contracts/api.md)を参照してください。

## 操作

1. ホーム右上のAアイコンからプロフィールを登録します。初回は履歴なし・Lv.1です。
2. Debug版ではプロフィール→アプリ設定の「LAN内のサーバーを探す」からPCを選び、設定を保存できます。PCは`run_lan.py`で起動します。選択したサーバー名から通信前に現在のIP・ポートを自動取得するため、IP変更時の再入力は不要です。「接続を確認」でモデル/DBの準備状態を確認します。手入力も可能で、AVDからは`http://10.0.2.2:8000/`を使用できます。Android 17では操作時にLANアクセスを許可します。[LAN起動・接続手順](../docs/lan-device-testing.md)を参照してください。
3. 「食事を撮影」でカメラを許可し、写真確認後に解析を開始します。前後カメラ切替・撮り直し・取消・通信再試行に対応しています。材料/19栄養値/状態/警告を確認し、区分・日時・写真を端末に残すかを選んで保存します。履歴の編集・削除、未来日や離れた保存日の選択も継続します。
4. 推薦には端末で集計した摂取量・個人別目標・部分値を送ります。1〜3品/1〜3候補と任意の栄養上限を指定でき、候補の料理から材料の重量基準・栄養・計算注記・外部レシピを確認できます。未知を0で埋めないため、未記録/欠損/部分値では比較できる候補が出ない場合があります。推薦だけでは食事・XPを記録しません。
5. 設定でテーマと接続先を保存できます。URL保存では通信せず、「接続を確認」でhealthを呼びます。Debug版は開発用HTTP接続に対応し、Release版はHTTPSのみです。

以前保存したサンプルは識別表示を維持し、通常の履歴・栄養集計・XPへ反映します。初期サンプルの自動投入はありません。食事10XP・100XPごとの成長・Lv.10上限を維持し、編集でXPを増やさず削除で当該XPを取り消します。画像はアプリ専用領域に保存し、不要な撮影写真・記録削除時の写真を削除します。向き/反転を補正して長辺1600px・JPEGへ変換し、GPSなどのEXIFを除去します。

## 端末内DBと更新時の引継ぎ

Roomの`meals.db`は端末内のデータベースです。version 2の6テーブルは`user_profiles`・`meals`・`meal_ingredients`・`meal_nutrition`・`characters`・`experience_logs`です。価格/予算テーブルや列を持ちません。サーバーへ経験値や履歴を送る処理はありません。

`data/local/MealMigrations.kt`の`MIGRATION_1_2`を本番DBビルダーへ登録しました。旧version 1から価格列と予算テーブルだけを除き、食事ID・解析ID・材料/栄養（null/0含む）・プロフィール・画像パス・モデル版・キャラクター/XPを引き継ぎます。旧警告の`PRICE_*`だけを除き、栄養/その他重量の警告を残します。読めない警告JSONは破棄しません。

子テーブルを退避してから親の食事テーブルを再構築するため、FKのCASCADE/SET NULLで履歴やXPを失いません。索引/一意制約・削除済みIDを含む自動採番の上限も保持し、失敗時はRoomの移行トランザクションで元へ戻します。データ全消去での更新は行いません。

食事/材料/栄養/XPを同一トランザクションで保存し、解析IDとイベントキーで二重保存/付与を防ぎます。日本時間の日付・未来日保存、栄養の欠損/部分値、同梱の成人エネルギー/たんぱく質参考値と対象条件は維持します。DataStoreの`api_base_url`・`onboarding_completed`・`theme_mode`も維持します。

## 構成

画面は`a_android/ui/screens/`、画面切替は`MealDesignApp.kt`、表示モデルは`LocalPresentation.kt`/`MealDemoData.kt`です。Repository/domainへ保存/集計を分離しています。旧`BudgetSummary.kt`から日付処理だけを`domain/JapaneseTime.kt`へ移し、予算処理と3つの予算画面は削除しました。

DB v1/v2のスキーマは`app/schemas/`で共有します。旧v1スキーマは移行テストの入力として残します。`network/ApiClient.kt`・`ApiCodec.kt`が通信/契約検証、`camera/MealCamera.kt`が画像管理、`state/RemoteViewModel.kt`が取消可能な通信と撮影待ち状態、`links/RecipeLink.kt`がhttp(s)の外部リンクを扱います。固定データ/旧画面はPreview・保存回帰テスト用で、通常導線には使用しません。画面と契約は[Android設計](../docs/android-design.md)・[データ契約](../docs/contracts/data.md)・[API契約](../docs/contracts/api.md)を参照してください。

## ビルド・検証

撮影/API接続後にDebug/Releaseビルド・Lint・単体6件・Android 17端末テスト35件を確認しました。端末テストは既存21件と通信8件・画像処理3件・接続画面3件です。MockWebServerで4 API、解析からRoom保存/重複防止/XP、503、壊れた応答、取消、画像のリダイレクト再送防止を検証しました。読み取り専用AVDでカメラ権限拒否/再要求/許可、プレビュー、撮影、写真確認、LAN許可、実サーバーhealth 200と撮影JPEGの送信後のMODEL_NOT_READY 503を確認しました。

実サーバーではモデル/DBが未準備のため、実モデル解析成功・実料理データを使う推薦/詳細の通し確認は未実施です。USB実機・minSdk端末も未検証です。以下の2026-12-15の記録は接続前の保存/DB移行に対する検証履歴です。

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

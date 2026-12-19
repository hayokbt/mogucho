# Pixel 5aでの実機試験（2026-12-19）

Android 14（API 34）のPixel 5aと、同一LANのLinux PCで確認しました。利用者の指定により実撮影は省き、既存のCC0料理写真を使いました。USBはAPKの導入と試験制御に使用し、API通信はWi-Fi経由です。`adb reverse`は使用していません。

PCは`192.168.11.3`、実機は`192.168.11.2`でした。サーバーはモデルv1.1.0と試験用の`data/lan-test.db`を使用しました。通常版と別IDの`com.example.device_side.devicetest`で試験し、通常版のプロフィール・履歴・設定へ試験データを書き込まない構成にしました。

## 実サーバーと画面操作の結果

実機の回帰テストは48件成功しました。実サーバー用の2件は通常の回帰実行ではスキップし、下記の明示実行で両方成功しました。Pythonサーバー258件、Android単体14件も成功しました。通常Debug版のビルドとLint（エラー0件）も確認しました。

`RealLanEndToEndTest`で次を連続実行し、成功しました。

| 項目 | 結果 |
| --- | --- |
| プロフィール | 試験用の年齢・身長・体重を画面から入力して保存 |
| LAN検索 | PCの広告を実機で検出し、サーバー名を選んで保存 |
| health | 実機からHTTP 200、`ok`、モデル・DBとも準備済み |
| 写真確認 | 用意済み写真をアプリの写真処理へ渡し、確認画面で表示 |
| 実モデル解析 | 画面の「この写真を解析」でLAN送信し、v1.1.0の実結果を受信 |
| 保存・履歴 | 料理名を編集して写真・材料・栄養をRoomへ保存し、履歴に表示 |
| XP・二重保存防止 | 10XP付与。同じ解析IDの再保存で食事・XPが重複しない |
| 編集 | 料理名を変更し、栄養値・XPは保持 |
| 通常の推薦画面 | 今回の食事は部分値のため空候補。エラーやサンプルへの置換なし |
| 別条件の推薦・詳細API | 明示的な既知の栄養条件で3候補を取得し、含まれる5料理の詳細を実機から取得 |
| 育成 | 画面に`10 / 100 XP`を表示 |
| 画面再作成 | 選択サーバー・食事・編集済み料理名を保持 |
| 削除 | 食事・材料・栄養・保存写真を削除し、XPを0へ戻す |

解析結果は6材料・総重量471.9g・`nutrition_status: partial`でした。画像処理後の写真を使った画面操作から解析結果受信まで約0.93秒でした。これは写真1枚の動作確認であり、精度評価やCPU単体の計測ではありません。

不明重量を持つ食事の推定値を完全値へ書き換えて推薦を出すことはしていません。別条件の確認では`current_nutrition={energy_kcal:520, protein_g:20}`、`target_nutrition={energy_kcal:2000, protein_g:60}`を使いました。詳細を取得した料理は`chicken_thigh_salt`・`rice_white`・`scrambled_eggs`・`rice_brown`・`salmon_salt`です。

## 接続先変更への追従

`RealLanReconnectTest`が成功しました。実機には`http://192.168.11.3:8000/`とサービス名を保存したまま、PCのサーバーを同名・8001番へ再起動しました。実機は設定を編集せずに`http://192.168.11.3:8001/`を取得し、health `ok`を確認しました。試験後はPCを8000番へ戻しました。

実際のLAN IPの付け替えは行っていません。IP変更そのものは単体テスト、実機では保存済みIP・ポートに固定されずサービス情報を解決し直すことを確認しています。

## 見つかった通信不具合と修正

解析・保存・編集後の推薦で`NETWORK_ERROR`が再現しました。診断ログは`unexpected end of stream`と`EOFException`で、サーバーが閉じたkeep-alive接続の再利用が原因でした。

`ApiClient`で待機接続をプールしない設定へ変更しました。操作ごとに接続を作り直し、自動再送・リダイレクトによる写真再送は引き続き無効です。修正後は同じ実機の一連の操作が成功しました。サーバー側の接続終了後に推薦できることと、写真送信の途中切断で自動再送しないことを回帰テストへ追加しました。診断用に一時追加した詳細ログは削除しました。

## 再実行

実機は1台だけ接続するか、対象を`ANDROID_SERIAL`で指定します。通常の回帰テストはリポジトリ直下から次を実行します。

```bash
cd device-side
./gradlew --offline -PmoguchoDeviceTest=true :app:connectedDebugAndroidTest
```

`-PmoguchoDeviceTest=true`はDebug版のアプリIDに`.devicetest`を追加します。通常のビルドには影響しません。`RealLanEndToEndTest`と`RealLanReconnectTest`は、必要な引数を指定しない通常実行ではスキップします。

実サーバー試験は、LANサーバーを起動し、試験用APKとテストAPKを明示的に導入してから実行します。`<端末ID>`と`<サーバー名>`は現在の値を指定します。

```bash
cd device-side
./gradlew --offline -PmoguchoDeviceTest=true :app:assembleDebug :app:assembleDebugAndroidTest
adb -s <端末ID> install -r app/build/outputs/apk/debug/app-debug.apk
adb -s <端末ID> install -r app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
```

試験アプリの`cache/live-meal.jpg`へ料理写真を配置し、試験アプリが初期状態であることを確認します。通常版のデータを消すコマンドは使用しません。以下はリポジトリ直下からの例です。

```bash
adb -s <端末ID> shell run-as com.example.device_side.devicetest mkdir -p cache
adb -s <端末ID> exec-in run-as com.example.device_side.devicetest sh -c 'cat > cache/live-meal.jpg' < ml/data/lan-smoke/beef-curry.jpg
adb -s <端末ID> shell am instrument -w -r -e class com.example.device_side.RealLanEndToEndTest -e liveServerName <サーバー名> com.example.device_side.devicetest.test/androidx.test.runner.AndroidJUnitRunner
```

同名サーバーを8001番へ再起動した後の追従試験:

```bash
adb -s <端末ID> shell am instrument -w -r -e class com.example.device_side.RealLanReconnectTest -e expectedLanPort 8001 com.example.device_side.devicetest.test/androidx.test.runner.AndroidJUnitRunner
```

試験用ビルドは通常Debug版と同じ出力先を使います。通常版APKへ戻す際は、`moguchoDeviceTest`を指定せずに`./gradlew :app:assembleDebug`を実行してください。

## 証跡と残る確認

このPCの`server-side/data/device-test-20261219/`に回帰テストXML、実サーバー試験の出力、段階ごとの画面画像9枚、`result.json`・`reconnect.json`・`summary.json`を保存しています。Git対象外です。サーバーログでも実機のLANアドレスからの解析・推薦・詳細のHTTP 200を確認しています。

試験後は専用アプリを削除し、通常IDのDebug版を実機へインストールしました。通常版の画面でこのPCのサーバー名を選んで保存し、health `ok`・モデル/DBとも「準備済み」を確認しています。通常版には試験用のプロフィール・食事・写真・XPを入れていません。接続設定画面も`normal-app-settings.png`として保存しています。

カメラの実撮影は利用者指定で未実施です。外部ブラウザでのレシピ表示、実LAN IPの変更、Android 14以外の実機での動作は今回の通し試験には含みません。

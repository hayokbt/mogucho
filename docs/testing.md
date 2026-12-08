# テストと動作確認

以下の実施結果は2026-12-07（日本時間）の初期ひな形の確認記録です。現在のAndroidには[6画面のUIデモ](android-design.md)があり、この初期画面の実行結果とは区別します。

## 2026-12-08: 役割変更・資料更新後の確認

| 対象 | 確認 | 結果 |
| --- | --- | --- |
| Android | `./gradlew :app:testDebugUnitTest :app:assembleDebug --offline` | 成功。既存単体テストとAPK生成を確認 |
| Androidの差分 | Kotlinからコメント・package宣言を除いて変更前後を比較 | 一致。移動した9ファイルはpackage宣言と実装予定コメントのみ。UIデモの実装は変更なし |
| サーバーの差分 | 変更したPythonのdocstringを除いた構文木を比較 | 一致。設計版・担当範囲の説明のみ更新。SQLも設計版コメントのみ更新 |
| Markdown | ローカルリンク・`git diff --check` | 成功 |
| 新版PDF4点 | 提供元とコピーのSHA-256比較 | すべて一致。旧版は履歴として保持 |
| ML | `ml/`・B担当メモ・モデル契約のGit差分 | 変更なし |

この更新では実機/AVDでのUIデモの操作確認は行っていません。6画面の進捗はコードを読んで記録したものです。サーバーの変更はdocstring・コメントのみのため、APIの再起動テストは行っていません。

## 2026-12-07: 初期ひな形の実施結果

| 対象 | 確認 | 結果 |
| --- | --- | --- |
| Android | `:app:testDebugUnitTest :app:assembleDebug` | 成功。最終の担当別ファイル・assetsを含めてビルド済み |
| Android単体テスト | 既存`ExampleUnitTest` | 1件成功。既存テンプレートの算術確認で、機能検証ではない |
| APK | `device-side/app/build/outputs/apk/debug/app-debug.apk` | 生成済み |
| Android実行 | 一時AVDへインストール・起動・初期画面表示 | 成功。Android 37の既存Medium_Phone AVDをread-only・snapshotなしで起動し、APKインストール・Activity起動・UI文字列・プロセス稼働を確認。確認後AVD停止 |
| FastAPI | `uv run --locked pytest`（`server-side/`内） | 5件成功 |
| FastAPI実起動 | Uvicornをlocalhost一時ポートで起動しHTTP確認 | health・`/docs`・`/redoc`・`/openapi.json`が200。確認後停止 |
| ML | 依存なしの`uv.lock`生成 | 成功。学習・推論・torch環境は未検証 |
| ファイル構成 | Python34ファイルの構文、TOML/lock、Android XML、Markdownのローカルリンク | 成功 |
| 参照資料 | コピーしたPDF4点の内容、基本設計差し替え | 原本と一致。基本設計はv1.1のみ配置 |

サーバーの5件は、healthが未準備状態を正しく返すこと、ドキュメントとOpenAPIの取得、未実装の解析・推薦・詳細が公開されていないことを確認します。実モデル・DBなしで実行しています。

AVDのUI階層で「もぐちょ」「開発用ひな形」「食事解析・記録・推薦・育成は未実装です。」を確認しました。ユーザーの既存AVDにスナップショットは保存していません。USB実機での確認は行っていません。

2026-12-07の資料更新時に、ユーザー共有の`ANDROID_HOME`・PATH設定を適用したシェルでも`emulator`・`adb`の解決、`Medium_Phone`の一覧表示、KVMが利用可能なことを確認しました。アプリのコード変更はなく、前回のエミュレーターでの実行結果を継続して記載しています。`sdkmanager`は未導入だったため、必要な場合の追加方法を[環境構築](setup.md)へ追記しました。

テスト時のPythonは3.12.3、uvは0.13.13。Python依存の実際の版は`server-side/uv.lock`が正です。Gradle・SDKは既存設定を使用しています。

pytestはネットワーク制限された実行環境でTestClientのイベントループが停止したため中断し、通常のローカル実行権限で5件すべて成功しました。StarletteからHTTPX利用の非推奨警告が1件出ます。失敗ではなく、今後テスト依存を更新する際の確認項目です。

## 再実行

リポジトリ直下から:

```bash
cd server-side
uv sync --locked
uv run --locked pytest
```

別のターミナルでリポジトリ直下から:

```bash
cd device-side
./gradlew :app:testDebugUnitTest :app:assembleDebug
```

Windowsでは`.\gradlew.bat`を使用します。

## 未確認の範囲

- 実機での表示、撮影・権限・オフライン操作、アプリからのAPI通信。
- 自宅LANの実機とPCの接続。実機・AVDブラウザからのAPI確認。
- 学習、モデル復元、実画像推論、精度・推論時間。
- 食品・価格・基準の取得/取込、DB制約・マイグレーション。
- 栄養/材料費/実費/予算計算、推薦、履歴保存・育成連携。
- Windows・macOSでの環境復元・ビルド。

## 機能実装後に追加する受入確認

| 担当 | 確認するシナリオ |
| --- | --- |
| A | 撮影→画像送信→結果確認→実費入力→保存。権限拒否・取消・通信失敗・再試行・オフライン |
| B | CPU復元・版/ラベル・非負重量・総重量整合、内部F1/MAEと外部対応率・除外理由 |
| C | 食品対応・調理状態・単位・微量/欠損/部分値、価格換算、9テーブルFK・seed再生成 |
| A | Room7テーブル、DataStore、同梱摂取基準・個人別目標、実費だけの予算消費・日本時間期間、編集削除と経験値重複/取消 |
| C / A | Aが算出した目標・摂取量・予算をAPIで渡し、Cが予算内の料理を推薦。価格不明除外・候補なし・外部レシピURL |
| 全員 | 同一コミット・モデル・マスターで撮影→推論→栄養/材料費→記録→実費集計→推薦→育成 |

数値の合格基準は[未決事項](decisions.md)で合意してから記載します。ダミー結果での成功を実モデルの精度確認として扱いません。

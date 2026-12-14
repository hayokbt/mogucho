# テストと動作確認

現在のAndroidは[19画面と端末内保存・集計・育成](android-design.md)を実装済みです。以下では現在の検証と過去のUIデモ・初期画面の実行記録を区別します。

## 2026-12-15: C03〜C05と購入材料・加工経路

`server-side/.venv/bin/python -m pytest -q`で172件成功。既存のFastAPI TestClient非推奨警告1件です。主な確認は以下です。

- 公式成分表形式の読込、微量/推定/欠損/注記、正誤照合、ファイルハッシュと失敗時ロールバック。
- ML55IDの維持、家計の空白・折返し名称と分類/結果コードの対応、別品目名の拒否。
- 多段の加工逆算と廃棄率補正1回、循環・不明親・未知/不正歩留まり、肉・穀類・粉の区分。
- 栄養対応がない材料でも価格を計算できること、代理価格・未計算油等の警告とpartial。
- 内部材料の追加/廃止と料理FKの維持、独自ID衝突の拒否、関連料理の無効化。
- Decimal円丸め・範囲、0と不明の区別、その他重量、計算CLI。

公式6資料の取得・SHA-256検証→新規DB→食品/材料取込→再取込を確認。2,538食品・ML55材料・45食品対応、購入49/加工27の内部76材料、ML価格44件（全額43・部分1）です。未登録11件と未計算の料理成分は[担当Cの引継ぎ表](owners/C-internal.md)へ記録しました。手書きの重量JSONによるごはん210g＋ブロッコリー90g＋その他20gは既知分354.6kcal・182円、双方partialです。魚の栄養未対応/価格推定可、ローストポテトのpartial、穀類の歩留まり不明による価格unavailableも確認しました。

実モデル・実画像推論、料理配合/再計算・推薦・業務HTTP APIはこの確認に含めていません。

## 2026-12-14: C01/C02のサーバー契約・DB初期化

`server-side/.venv/bin/python -m pytest -q`で101件成功しました。Python 3.12.3・SQLite 3.45.1・既存のFastAPI/Pydantic環境で実行し、依存とロックは変更していません。既存のStarlette/HTTPX非推奨警告が1件あります。

- API型とJSON例、厳密な型/値域、19栄養項目のnull/0、価格状態・重量合計・候補順位、部分栄養値、HTTP URL、Android/MLとの項目整合を検証。
- OpenAPI componentsの参照解決、healthのみ公開、共通404/405/422/500/業務エラーを検証。
- DB9テーブル、食品番号の先頭0、NULL・原資料フラグ、型/CHECK/FK制約と削除方針を検証。
- 新規DB生成・CSV取込の全体ロールバック、既存DBの保護、読取専用接続、スキーマ版/列不一致・破損を検証。
- 別ディレクトリからの初期化CLI実行と、既存パスでの再実行失敗を検証。

一時DBをCLIで生成し、Uvicornをlocalhostの一時ポートで実起動する確認も成功しました。空の9テーブル、healthの`degraded`・DB準備済み、OpenAPIの型、未登録ルートの共通404を確認し、プロセスと一時データを終了・削除しています。

テストDB/CSVは一時ディレクトリだけに作成します。食品Excel取込、実マスター、栄養/材料費計算、実モデル、解析/推薦/料理詳細API、Androidとの通信結合は未実装/未検証です。healthの`database_ready`は空DBでも構造が揃えばtrueとなり、データの充足を証明しません。

## 2026-12-13: 保存処理・履歴・プロフィールの確認

| 対象 | 確認 | 結果 |
| --- | --- | --- |
| Debugビルド | `:app:assembleDebug` | 成功 |
| 単体テスト | `:app:testDebugUnitTest` | 10件成功（既存テンプレート1件・保存ルール9件） |
| 保存系端末テスト | `LocalStorageTest` | 6件成功。重複保存・編集/削除とXP・子データ削除・ロールバック・DB再オープン・DataStore復元・同梱基準読込 |
| UI回帰テスト | `LocalUiRegressionTest` | 3件成功。未来日の履歴から詳細を開く操作、10年先の保存日の直接選択、プロフィール未変更で再保存した身長/体重の精度 |

検証はJDK21を明示し、既存のAndroid 17 / Medium_Phoneエミュレーターで実施しました。端末テストはテスト用DB・設定ファイルと画面内のテストデータを使用します。アプリの既存データは初期化していません。

未来日の記録は今日から最終保存日まで前後移動でき、日付メニューから記録のある日へ直接移動できます。プロフィール編集では`170.25`cm・`60.25`kgをそのまま保存コールバックへ渡すことを検証しています。

リポジトリ直下からの再実行例（接続済み端末が必要）:

```bash
cd device-side
JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 ./gradlew \
  -Dorg.gradle.java.home=/usr/lib/jvm/java-21-openjdk-amd64 \
  :app:assembleDebug :app:testDebugUnitTest :app:connectedDebugAndroidTest \
  -Pandroid.testInstrumentationRunnerArguments.class=com.example.device_side.LocalStorageTest,com.example.device_side.LocalUiRegressionTest \
  --offline
```

JDKのパスはこの検証環境のものです。各自のフルJDKのパスに置き換えます。`--offline`は依存がキャッシュ済みの場合に使います。全19画面の操作網羅・実撮影・実APIとの連携・全項目の正確性を証明するテストではありません。

## 2026-12-08: Android UI拡張後の資料確認

17画面の画面切替・各画面のComposable/Preview、共通部品・固定データへの分割、卵キャラクターPNG10枚とレベル対応表をコードで確認し、Androidの資料へ反映しました。プロフィール・予算の入力、記録編集、外部レシピ、経験値表示はデモの範囲を記載しています。

今回の変更は`docs/`内のAndroidに関する記述のみです。Markdownのローカルリンクと差分を確認し、Androidコード・画像は変更していません。拡張後の17画面について、今回の資料更新ではビルド・実機/AVDの操作テストは実施していません。下記のビルド成功記録は役割変更時点のものです。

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

## 未確認・今後の確認範囲（2026-12-13時点）

- USB実機での表示、全19画面の操作網羅、撮影・権限・オフライン操作、アプリからのAPI通信。
- 自宅LANの実機とPCの接続。実機・AVDブラウザからのAPI確認。
- 学習、モデル復元、実画像推論、精度・推論時間。
- サーバーの食品/価格の実データ取込・マスター充足。DBの型/CHECK/FK・初期化は2026-12-14に検証済み。今後のAndroid/サーバースキーマ変更時のマイグレーション。
- サーバーの材料重量からの栄養/材料費計算・推薦。実画像/API結果を保存・集計・育成まで通す一連の動作。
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

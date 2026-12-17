# 環境構築と起動

2026-12-15の[価格・予算廃止](price-budget-removal.md)はdocs→Android→サーバーの順に実装します。第2段階のAndroidは16画面・Room version 2・価格/予算なしへ更新済みです。サーバーも価格なしの契約・SQLite version 2・8テーブル、新規生成/旧DB移行へ対応済みです。

原本の[環境構築ガイドv1.2](references/v1.2/food_app_environment_setup_v1.2_fixed.pdf)を、今回のパスと実装状況に合わせた手順です。コマンドは各節の開始時点でリポジトリ直下にいる想定です。

## A: Android（B/Cは結合確認時に必要に応じて準備）

Android Studioで`device-side/`を開き、SDK Managerでプロジェクトが指定するSDK・Build Toolsを用意します。既存設定はAGP 9.5.3、Gradle 9.6.0、compile/target SDK 37、min SDK 24です。バージョンの正は`device-side/gradle/libs.versions.toml`・Wrapper・`app/build.gradle.kts`です。

Gradle DaemonのJVM条件は`gradle/gradle-daemon-jvm.properties`でJava 21へ統一しました。`compileOptions`のJava 11は生成するコードの互換性で、Gradle実行用JDKとは別です。完全なJDK 21（`javac`・`jlink`を含む）を使用してください。JVM条件は`JAVA_HOME`や`org.gradle.java.home`より優先されるため、環境変数だけを変えてJava 25のまま動かす手順は使いません。対応JDKが見つからない場合に使うOS別のダウンロードURLも同じファイルに記録しています。

Android Studioで`device-side/`を開き、Settings → Build, Execution, Deployment → Build Tools → GradleのDaemon JVM criteriaを21に揃えてSyncします。プロジェクトに個人のJDK絶対パスは保存しません。SDKのローカルパスは`local.properties`に置き、共有しません。[AndroidのJDK設定](https://developer.android.com/build/jdks)、[GradleのDaemon JVM条件](https://docs.gradle.org/current/userguide/gradle_daemon.html#sec:daemon_jvm_criteria)を参照してください。

```bash
cd device-side
./gradlew --version
./gradlew :app:testDebugUnitTest :app:assembleDebug
```

Windows PowerShellは`.\gradlew.bat`を使います。APKの出力先は`app/build/outputs/apk/debug/app-debug.apk`です。実機のUSBデバッグを有効にするか、minSdk以上のAVDを用意し、Android StudioのRunで起動します。

```bash
adb devices -l
```

現在は16画面で、Room・DataStoreの端末内保存と旧DBからの移行を実装済みです。初回は履歴・プロフィールなし、キャラクターはLv.1です。Aアイコンからプロフィールを登録し、金額入力なしでサンプル食事を保存できます。サンプル保存も栄養集計・XPへ反映され、再起動後に復元します。撮影・API・推薦は未接続です。操作・画面選択・ファイル構成は[Androidの画面・保存の進捗](android-design.md)を参照してください。

### Linux / Bashでエミュレーターをコマンドから使う

SDKを`$HOME/Android/Sdk`へ入れた場合、次の設定で`emulator`と`adb`を名前だけで実行できます。SDKの場所が違う人は`ANDROID_HOME`を自分のパスに変えてください。

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
export PATH="$PATH:$ANDROID_HOME/emulator"
export PATH="$PATH:$ANDROID_HOME/platform-tools"
export PATH="$PATH:$ANDROID_HOME/cmdline-tools/latest/bin"
```

`export`を実行した設定はそのターミナルで有効です。新しいターミナルでも使いたい場合は、自分のシェル設定ファイル（Bashなら通常`~/.bashrc`）へ一度だけ追記し、ターミナルを開き直します。

```bash
command -v emulator
command -v adb
emulator -list-avds
emulator -accel-check
```

`emulator -list-avds`で表示された名前を指定して起動します。以下の`Medium_Phone`は今回の環境の例です。AVDがない場合はAndroid StudioのDevice Managerで作成してください。

```bash
emulator -avd Medium_Phone
```

起動したターミナルはそのままにし、別のターミナルでリポジトリ直下からビルド・インストール・起動を行います。別のターミナルにも上記PATH設定が必要です。

```bash
cd device-side
./gradlew :app:assembleDebug
adb devices -l
adb -e install -r app/build/outputs/apk/debug/app-debug.apk
adb -e shell am start -W -n com.example.device_side/.MainActivity
```

これはエミュレーターが1台のときの例です。複数起動している場合は`adb devices -l`に出た端末名を使い、`adb -e`を`adb -s emulator-5554`などに置き換えます。`device`と表示され、起動が完了してからインストールしてください。終了はエミュレーターのウィンドウを閉じます。

今回の確認では、このPATH設定で`emulator`・`adb`、既存AVD一覧、KVMの利用可否を確認できました。前回は同じ`Medium_Phone`を一時モードで実際に起動し、APKのインストールと初期画面を確認済みです。[検証結果](testing.md)を参照してください。

`cmdline-tools/latest/bin`をPATHへ追加するだけでは、`sdkmanager`自体はインストールされません。今回の環境にはそのディレクトリがなく、`sdkmanager`は見つかりませんでした。エミュレーターの起動・APK確認には支障ありません。CLIでSDKを管理する場合は、Android StudioのSDK Manager → SDK Toolsから「Android SDK Command-line Tools (latest)」を追加してください。

## 全員: uv / Python

[uvの公式インストール手順](https://docs.astral.sh/uv/getting-started/installation/)でOSに合ったuvを導入します。Pythonは初期指定の3.12系を使用します。

```bash
uv --version
uv python install 3.12
```

今回の検証環境にはuvがなかったため、検証用uvは`/tmp/mogucho-tools/uv`にのみ配置しました。システム全体へインストールはしていません。各メンバーのPCでは上記の導入を行ってください。

## A / C: FastAPI

```bash
cd server-side
uv sync --locked
uv run --locked pytest
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

PCのブラウザで<http://127.0.0.1:8000/docs>と<http://127.0.0.1:8000/api/v1/health>を開きます。停止はCtrl+C。モデル・DB不要で起動します。`scaffold`・`model_loaded: false`・`database_ready: false`が正しい初期状態です。

C01/C02の型・DB初期化は実装済みです。`server-side/`で`uv run --locked python scripts/init_db.py`を実行すると、空のversion 2・8テーブルを新規生成します。既存DBは上書きしません。生成後のhealthは`degraded`・`database_ready: true`・`model_loaded: false`です。空DBの構造確認であり、実データやモデルの準備完了ではありません。初期化・CSV形式・環境変数・JSON例は[サーバーREADME](../server-side/README.md)へ。

C03〜C06の食品/材料取込と標準料理11品の再計算も実装済みです。[サーバーREADME](../server-side/README.md)の順で取り込み、`uv run --locked python scripts/rebuild_recipes.py`を実行すると、`GET /api/v1/recipes/rice_white`等を利用できます。食品・材料の再取込後も料理の再計算が必要です。モデル不要で詳細/推薦APIを利用できます。画像解析ルートも公開済みで、実推論には任意の`inference` extra・`PYTHONPATH`・`MOGUCHO_MODEL_DIR`を設定します。[CPUモデル接続手順](../server-side/README.md#任意のcpuモデル接続)を参照してください。AndroidのAPI接続は後続です。

`uv sync --locked`は共有ロックの整合性を確認して復元します。依存変更時は担当が`uv add`等で`pyproject.toml`と`uv.lock`を一緒に更新します。[uv公式: ロックと同期](https://docs.astral.sh/uv/concepts/projects/sync/)

## B: 機械学習の作業環境

```bash
cd ml
uv sync --locked
uv run --locked python --version
```

MLの現在の依存・CPU/CUDA設定は[MLのREADME](../ml/README.md)と`ml/pyproject.toml`・`ml/uv.lock`に従います。CのCPU復元用環境もBと合わせます。モデル定義・コードと依存環境が揃ってから[モデル受け渡し](contracts/ml.md)を進めます。

Nutrition5k・GT_Mensa_2025の取得は環境構築PDF p.4を参照します。p.5のうち、食事摂取基準2025の取得・Android同梱用の加工はA、食品成分・料理マスターはCが担当します。既存のデータ取得状況は[出典台帳](data-sources.md)を参照してください。小売物価統計/家計調査は廃止前の記録です。取得CLIは食品成分表と正誤表の2資料だけを扱います。学習・MLは変更していません。

## 同じPCのAVD / 自宅LANの実機

| アクセス元 | サーバー起動のhost | 接続先 |
| --- | --- | --- |
| PCのブラウザ | `127.0.0.1` | `http://127.0.0.1:8000/` |
| 同じPCのAndroid AVD | `127.0.0.1` | `http://10.0.2.2:8000/` |
| 同一自宅LANのAndroid実機 | `0.0.0.0` | `http://<PCのLAN IPv4>:8000/` |

実機で試す場合はサーバーを停止し、`server-side/`から次で起動し直します。

```bash
uv run --locked uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

PCと実機を同一LANに接続し、必要な場合は自宅LANからのTCP 8000だけをファイアウォールで許可します。ルーターのポート開放や一般公開は行いません。VPN・共有サーバーは必須ではありません。

`0.0.0.0`は待受用です。Androidの接続先にはPCのIPv4を使います。実機の`localhost`は実機自身です。プロフィール→アプリ設定からDataStoreへ接続先を保存でき、末尾`/`へ正規化します。現段階ではURLを保存しても通信しません。

`INTERNET`と`ACCESS_LOCAL_NETWORK`は宣言済み、HTTP許可はdebugビルド専用です。target SDK 37以上のAndroid 17では、AがLAN接続前の実行時許可処理を実装する必要があります。[Android公式: LAN権限](https://developer.android.com/privacy-and-security/local-network-permission)

現段階の確認順序はPCブラウザ→実機/AVDのブラウザの`/docs`までです。アプリからのAPI通信は未実装です。実機/AVD接続とLAN通信の検証状況は[テスト記録](testing.md)へ。

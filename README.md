# もぐちょ — 食生活支援Androidアプリ

要件定義v0.2・基本設計v1.2・役割分担v1.2・環境構築v1.2に基づく開発用プロジェクトです。AはAndroid全般、Bは機械学習、CはPythonサーバー全般を担当します。

2026-12-19: 料理以外の画像を登録してXPが増える問題に対応しました。解析前の料理判定と、Androidの登録拒否・撮り直し表示を追加しています。別PCでは料理判定モデルの取得が必要です。[導入手順と動作確認](docs/non-food-rejection.md)を参照してください。

2026-12-19: モデルv1.1.0を取得し、LANのサーバー自動検出を追加しました。Pixel 5a（Android 14）で、用意済み写真の実モデル解析→保存/編集→推薦→削除と、接続先変更への追従を確認しました。待機中に閉じたHTTP接続の再利用による通信不具合も修正しました。実撮影は利用者指定で省略しています。モデルと試験用DBはこのPCのGit対象外ファイルです。[LAN起動・接続手順](docs/lan-device-testing.md)・[実機試験記録](docs/device-test-2026-12-19.md)を参照してください。

2026-12-15に**価格推定・実費/食費・予算管理を廃止**する方針へ変更しました。栄養・食事記録・育成・栄養に基づく推薦は継続します。[変更範囲と3段階の作業](docs/price-budget-removal.md)を参照してください。Androidとサーバーは価格/予算なしの契約に対応済みです。サーバーの画像解析・栄養推薦・任意CPUモデル読込とAndroidのAPI通信を実装済みです。原本PDFと旧検証結果は履歴です。

**このREADMEと`docs/`のコマンド例は、基本的にLinux／Bash向けです。Windows（PowerShell・コマンドプロンプト）向けのコマンドや手順には、現時点では対応していません。**

Androidは16画面と端末内のRoom version 3・DataStore保存を実装済みです。価格/予算/実費を外し、プロフィール・食事保存/編集/削除・栄養集計・経験値/育成・設定の復元を維持しています。旧端末DBから履歴・栄養・XPを引き継ぎます。撮影・解析・推薦・外部URLの通常導線は接続済みです。[最新のAndroid対応](docs/hackathon-android.md)と[ビルド/移行手順](device-side/README.md)を参照してください。FastAPIはhealth・画像解析・推薦・価格なしの料理詳細を公開しています。

```text
mogucho/
├── device-side/      Android Studioプロジェクト（既存設定を継承）
│   └── app/src/main/java/com/example/device_side/
│       ├── a_android/   A: UI・撮影・通信・育成・端末内処理
│       │   ├── data/    A: Room・DataStore・Repository
│       │   └── domain/  A: 個人別基準・栄養集計・経験値保存
│       ├── ui/theme/    A: 既存Composeテーマ
│       └── MainActivity.kt
├── server-side/      C: FastAPI・SQLite・栄養計算・推薦・モデル統合
│   ├── app/{api,schemas,services,database}/
│   ├── scripts/      DB生成・食品取込・料理再計算の実装場所
│   ├── seed/         共有可能なマスターCSVの配置場所
│   ├── data/         生成DB・取込元（Git対象外）
│   ├── models/       同一版のモデル一式（Git対象外）
│   └── tests/        起動確認テスト
├── ml/               B: 前処理・モデル・学習・推論・評価
│   ├── src/food_ml/  コメント付きPythonファイル
│   ├── data/         学習・外部評価データ（Git対象外）
│   └── artifacts/    学習出力（Git対象外）
└── docs/             原本PDF・開発手順・担当別メモ・共通契約・検証記録
```

PDFの`android/`は`device-side/`、`server/`は`server-side/`に読み替えます。旧`c_internal/`の未実装ファイルはA担当の`a_android/data/`・`domain/`へ移しています。Bの学習コードは`ml/`に分け、サーバーへの統合はCが担当します。実名は資料にないため、担当A/B/Cを使っています。

## 最初に読むもの

**開発資料の目次は[docs/README.md](docs/README.md)にあります。** Gitの使い方、環境構築、担当別メモ、共通仕様、テスト結果は、ここから探せます。

初めて参加する場合は、[Git入門](docs/git-guide.md) → [環境構築・起動](docs/setup.md) → [担当と作業場所](docs/roles.md)の順に読んでください。

## FastAPIを起動する

Python 3.12とuvが必要です。以下はリポジトリ直下から実行します。

```bash
cd server-side
uv sync --locked
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

- 起動確認: <http://127.0.0.1:8000/api/v1/health>
- APIドキュメント: <http://127.0.0.1:8000/docs>
- テスト: `server-side/`で`uv run --locked pytest`

```json
{"status":"scaffold","model_loaded":false,"database_ready":false,"model_version":null}
```

料理詳細`GET /api/v1/recipes/{recipe_id}`・画像解析`POST /api/v1/meals/analyze`・栄養推薦`POST /api/v1/recommendations`を公開しています。解析はJPEG/PNGを10MBまで受信し、画像/結果を保存しません。推薦は欠損・部分値・上限を考慮し、重複なし最大3品/3候補を返します。OpenAPIに各ルート・型・共通エラーを掲載しています。

`server-side/`で`uv run --locked python scripts/init_db.py`を実行するとversion 2・8テーブルのDBを新規作成できます。初期CSV seedは空で、既存DBは上書きしません。食品・材料の専用取込後、`uv run --locked python scripts/rebuild_recipes.py`で標準料理11品の栄養を生成します。価格資料は不要です。旧DBは`scripts/migrate_db.py --db <既存DB>`で明示移行します。DB構造が揃うとhealthは`degraded`・`database_ready: true`になります。モデルは`inference` extraと`MOGUCHO_MODEL_DIR`で任意にCPUへ読み込み、healthへ反映します。モデルなしでも推薦/詳細を利用でき、解析時は503 `MODEL_NOT_READY`です。[サーバーの手順](server-side/README.md)を参照してください。

## Androidをビルドする

Android Studioで`device-side/`を開き、SDKとGradle JDKを設定します。Gradle・SDKの版は既存のプロジェクト設定に従います。

```bash
cd device-side
./gradlew :app:testDebugUnitTest :app:assembleDebug
```

詳細は[環境構築](docs/setup.md)を参照してください。アプリのAPIクライアントは実装済みです。同一LANのPCへ接続する際は[実機試験手順](docs/lan-device-testing.md)に従ってDebug版とPCのLANアドレスを使用します。

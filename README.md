# もぐちょ — 食生活支援Androidアプリ

要件定義v0.2・基本設計v1.2・役割分担v1.2・環境構築v1.2に基づく開発用プロジェクトです。AはAndroid全般、Bは機械学習、CはPythonサーバー全般を担当します。

2026-12-15に**価格推定・実費/食費・予算管理を廃止**する方針へ変更しました。栄養・食事記録・育成・栄養に基づく推薦は継続します。[変更範囲と3段階の作業](docs/price-budget-removal.md)を参照してください。今回はdocsのみで、Android/サーバーの価格機能はまだ残っています。原本PDFと旧検証結果は履歴です。

**このREADMEと`docs/`のコマンド例は、基本的にLinux／Bash向けです。Windows（PowerShell・コマンドプロンプト）向けのコマンドや手順には、現時点では対応していません。**

変更前の現行Androidは19画面とRoom・DataStoreによる端末内保存を実装済みです。プロフィール・予算・食事の保存/編集/削除、実費・栄養集計、経験値・育成、設定の再起動後の復元に対応しています。撮影・解析・推薦はサンプル表示または未接続で、サンプル食事の保存も実費・栄養・経験値へ反映されます。[Androidの画面・保存の進捗](docs/android-design.md)に範囲を記録しています。FastAPIにはhealth APIがあります。DB・モデル・外部データがなくてもサーバーを起動できます。healthの`status: scaffold`はひな形の稼働を示し、モデル・DBの準備完了を意味しません。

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

## 現行FastAPIを起動する（サーバー改修前）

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

料理詳細`GET /api/v1/recipes/{recipe_id}`を実装済みです。解析・推薦はPydantic型とJSON例を実装済みで、HTTPルートは未登録です。型は`/openapi.json`の`components.schemas`から確認でき、未登録ルートは共通JSONの404を返します。

`server-side/`で`uv run --locked python scripts/init_db.py`を実行すると9テーブルのDBを新規作成できます。初期CSV seedは空で、既存DBは上書きしません。食品・材料・価格の専用取込後、`uv run --locked python scripts/rebuild_recipes.py --require-complete`で標準料理11品の栄養・材料費を生成します。DB構造が揃うとhealthは`degraded`・`database_ready: true`になります。実モデル統合・画像解析・推薦は後続です。[サーバーの手順](server-side/README.md)を参照してください。

## 現行Androidをビルドする（Android改修前）

Android Studioで`device-side/`を開き、SDKとGradle JDKを設定します。Gradle・SDKの版は既存のプロジェクト設定に従います。

```bash
cd device-side
./gradlew :app:testDebugUnitTest :app:assembleDebug
```

詳細は[環境構築](docs/setup.md)を参照してください。アプリのAPIクライアントは未実装のため、アプリからの通信確認は今後行います。

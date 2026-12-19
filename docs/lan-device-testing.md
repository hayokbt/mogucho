# 同一LANでのAndroid実機試験

2026-12-19、このPCでモデルv1.1.0・栄養マスターを準備し、4 APIのHTTP 200を確認しました。同日、IPを手入力せずに使えるLAN自動検出を追加しました。Pixel 5a（Android 14）で、用意済み写真の解析→保存→編集→推薦→削除と、同名サーバーのポート変更への追従が成功しました。実撮影は利用者指定で省略しています。[実機試験の記録](device-test-2026-12-19.md)。

## このPCでの起動

リポジトリ直下から実行します。モデルとDBの準備は済んでいるため、再生成は不要です。

料理以外の画像を拒否するため、材料モデルに加えて料理判定モデルも必要です。このPCには取得済みです。別PCでは下の初回準備に含まれる`download_food_detector.py`を実行してください。[判定の仕様](non-food-rejection.md)。

```bash
cd server-side
PYTHONPATH=../ml/src \
MOGUCHO_MODEL_DIR=models/ingredient_model/v1.1.0 \
MOGUCHO_DB_PATH=data/lan-test.db \
.venv/bin/python scripts/run_lan.py
```

起動済みの場合はそのプロセスを使用します。停止は起動したターミナルでCtrl+Cです。モデルは起動時に1回だけCPUへ読み込みます。LAN用の依存がない場合は先に`uv sync --locked --extra inference --extra lan`を実行してください。

サーバー名の既定値は`mogucho-<PCのホスト名>`です。このPCでは`mogucho-tyanoura-MS-7C96`です。同じホスト名のPCがある場合は、`scripts/run_lan.py --name mogucho-team-c`のようにチーム内で異なる名前を指定し、次回も同じ名前で起動します。`--port 9000`のようなポート変更にも対応し、Androidが広告からポートを取得します。

IP変更はPC側が約3秒ごとに監視し、同じサーバー名で広告を更新します。Androidは通信前に現在のIPとポートを解決します。選択した名前が見つからないときはエラーになり、別のPCへ自動で切り替えたり、保存済みの古いIPへ写真を送ったりしません。検索は最大8秒です。

手入力で確認する場合、今回のPCのLANアドレスは`192.168.11.3`でした。`ip -brief -4 address`で現在のアドレスを確認できます。

```bash
curl http://192.168.11.3:8000/api/v1/health
```

期待する応答:

```json
{"status":"ok","model_loaded":true,"database_ready":true,"model_version":"1.1.0"}
```

## Androidの準備・操作

1. PCとAndroidを同一LANへ接続します。ゲストWi-Fiなど端末同士の通信を遮断する接続では確認できません。
2. Android StudioでDebug版をRunするか、生成した`device-side/app/build/outputs/apk/debug/app-debug.apk`をインストールします。USB接続時はリポジトリ直下から`adb install -r device-side/app/build/outputs/apk/debug/app-debug.apk`でもインストールできます。
3. アプリのプロフィール→アプリ設定で「LAN内のサーバーを探す」を押します。LANアクセスの許可を求められたら許可します。
4. 使うPCのサーバー名を選び、「設定を保存」します。複数のPCが見つかった場合も、最初に選んだサーバーを使い続けます。以後はIPを入力し直す必要はありません。
5. 「接続を確認」でモデルとDBの準備状態を確認します。自動検出とLANのHTTP接続はDebug版向けです。Release版はHTTPSのみです。
6. プロフィールを登録し、「食事を撮影」からカメラを許可して撮影・解析します。材料・重量・栄養を確認し、料理名を編集して保存します。履歴と栄養・XPへの反映を確認します。
7. 推薦を取得し、料理詳細と外部レシピへの遷移を確認します。推薦は摂取量・目標が比較可能な場合に返ります。未記録や部分値では空候補になる場合があります。

見つからない場合は同一LAN・サーバー起動・UDP 5353（mDNS）の通過を確認します。到達できない場合はPCのファイアウォールのTCP 8000（変更した場合はそのポート）と、Wi-Fiの端末間通信制限も確認します。VPN利用時などはPCの既定経路が試験用LANを向いている必要があります。ルーターを越えた探索には対応していません。

手入力のURLも引き続き使えます。`http://<PCの現在のIP>:8000/`などを入力すると自動接続の選択が解除されます。末尾に`api/v1`を付けません。端末の`localhost`は端末自身、`10.0.2.2`はAVD用です。AVDとPC間でmDNSが届かない場合は`http://10.0.2.2:8000/`を使用します。

## 別PCでの初回準備

Python 3.12とuvを用意し、リポジトリ直下で`git pull --ff-only origin main`を実行します。v1.1.0は最新の`ml/`コードが必要です。

```bash
cd ml
uv sync --locked
```

[共有Driveのv1.1.0フォルダ](https://drive.google.com/drive/folders/1-xBe5K0IDajypaHFK-_XvZ69lMM76PFe?usp=sharing)から`model_weights.pth`・`model_config.json`・`ingredient_labels.json`をダウンロードし、`server-side/models/ingredient_model/v1.1.0/`へまとめて配置します。外部評価のJSON/CSVは不要です。

サーバー依存と試験専用のDBを準備します。以下はリポジトリ直下から、新規の`data/lan-test.db`を作る手順です。既存DBは上書きしません。

```bash
cd server-side
uv sync --locked --extra inference --extra lan
uv run --locked --extra inference --extra lan python scripts/download_food_detector.py
uv run --locked --extra inference --extra lan python scripts/init_db.py --db data/lan-test.db
uv run --locked --extra inference --extra lan python scripts/download_material_sources.py
uv run --locked --extra inference --extra lan python scripts/import_foods.py --db data/lan-test.db
uv run --locked --extra inference --extra lan python scripts/import_materials.py --db data/lan-test.db --labels models/ingredient_model/v1.1.0/ingredient_labels.json
uv run --locked --extra inference --extra lan python scripts/rebuild_recipes.py --db data/lan-test.db
```

その後、冒頭のコマンドで起動します。このPCでは既存の`data/food_master.db`が旧v1だったため、別名の`data/lan-test.db`を作りました。既存DBを使う場合の移行は[サーバーREADME](../server-side/README.md#既存v1-dbの移行)を参照してください。

## 今回の確認結果

| 確認 | 結果 |
| --- | --- |
| mainの更新 | `git pull --ff-only origin main`で最新と確認 |
| モデル | v1.1.0、ResNet50＋EfficientNetV2-S×2、55材料、重み259,569,411バイト |
| 依存 | `ml/`の`uv sync --locked`とサーバーの`--extra inference`同期が成功 |
| CPUで実写真を推論 | `try_predict.py --cpu`成功。読み込み約1.0秒、準備後1回の推論164ms（このPC・写真1枚での測定） |
| DB | 試験用v2 DB、55モデル材料の有効化・栄養対応、標準11料理 |
| health | LANアドレスへのHTTP 200、`ok`・モデル/DBとも準備済み |
| 画像解析 | 実写真のmultipart送信でHTTP 200、v1.1.0・5材料・総重量438.1g・栄養を応答（約281ms） |
| 推薦 | HTTP 200、3候補 |
| 料理詳細 | 推薦に含まれる5種類すべてHTTP 200 |
| Android | `./gradlew --offline :app:assembleDebug`成功 |
| サーバー回帰テスト | 258件成功、既存のStarlette非推奨警告1件（ローカル通信を許可した環境で実行） |
| LAN広告 | 実際のmDNS検索でサーバー名・IP・ポートを取得し、その接続先でhealth `ok`を確認 |
| IP変更 | サーバーの同名再登録、AndroidのIP/ポート再解決、別PCへ切り替えない処理を単体テストで確認。実LANのIPを変更しての実機確認は未実施 |
| Android単体テスト | 14件成功（IP/ポート変更・別PCの除外・取消を含む） |
| Android端末テスト | Android 17の一時AVDで関連21件成功。標準NSDの広告/探索、選択UI、設定の再起動復元・手動への切替、既存API通信を確認 |
| Android実機 | Pixel 5aからLAN検索・health・用意済み写真の実解析・保存/編集/削除・XP・推薦を確認。部分値の空候補と別条件での3候補/5料理詳細を区別して確認 |
| 実機の接続先変更 | 保存済みの8000番を編集せず、同名サービスの8001番を取得してhealth成功。試験後8000番へ復帰 |
| 未確認 | 実撮影、外部ブラウザでのレシピ表示、実LAN IPの付け替え |

実写真は既存MLスクリプトにある[Wikimedia Commonsのカレー写真（CC0）](https://commons.wikimedia.org/wiki/File:Beef_curry_rice_003.jpg)1枚を使用しました。これは機能の疎通確認であり、推論精度の評価ではありません。MLの`dish_name`は`null`のまま、APIの初期名は「食事」です。

モデル・DB・写真・ローカル検証結果はGit対象外です。HTTP検証の要約はこのPCの`server-side/data/lan-smoke-result.json`、写真と出典は`ml/data/lan-smoke/`にあります。

## 自動検出の方式

開発用DNS-SDサービス`_mogucho._tcp.local.`をPythonのzeroconfで広告し、Androidの`NsdManager`で探します。TXTは`app=mogucho`・`api=v1`、接続先はSRVのポートとIPv4アドレスです。APIのリクエスト・応答は変更していません。通常のuvicorn起動では広告せず、`run_lan.py`で起動したときに有効になります。

AndroidはDataStoreの`api_service_name`に選択名を保存します。既存の`api_base_url`・テーマ・プロフィール設定は保持します。検索の停止・画面からの離脱・通信取消で探索を終了し、マルチキャスト受信も解放します。

参考: [AndroidのNSD](https://developer.android.com/develop/connectivity/wifi/use-nsd)、[python-zeroconf API](https://python-zeroconf.readthedocs.io/en/latest/api.html)。

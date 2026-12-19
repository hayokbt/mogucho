# 料理以外の画像の登録・経験値付与を止める（2026-12-19）

材料モデルv1.1.0は55材料の推定用であり、画像が料理かどうかの判定器ではありません。料理でない画像に材料を推定した場合も、そのまま保存できていたため、材料推定の前に独立した食べ物/非食べ物の判定を追加しました。`ml/`の材料モデル・55ID・出力契約は変更していません。

## 動作

1. 画像形式・容量・画素数を従来どおり検証します。
2. サーバー上の料理判定モデルで食べ物/非食べ物を判定します。非食べ物側が高い場合、または同率の場合は422 `NOT_FOOD_IMAGE`を返し、材料推定を実行しません。
3. 食べ物側が高い場合だけ材料モデルを呼びます。材料が空、またはすべて重量0の場合は422 `FOOD_NOT_RECOGNIZED`を返します。
4. Androidは「料理の写真ではありません」または「料理を確認できませんでした」と理由を表示します。登録ボタンはなく、料理の撮り直しと写真確認への戻りを案内します。食事・XPは作りません。
5. Androidの受信検証・結果画面・保存処理でも、正の重量を持つ材料がない結果の保存を止めます。APIを通らず保存処理へ渡しても、食事・材料・栄養・XPを追加しません。

200の解析JSONの項目は変更していません。既存の記録やXPを遡って削除する処理は行いません。

## 別PCの準備

`server-side/`で実行します。

```bash
uv sync --locked --extra inference --extra lan
uv run --locked --extra inference --extra lan python scripts/download_food_detector.py
```

その後は通常の`PYTHONPATH`・`MOGUCHO_MODEL_DIR`・`MOGUCHO_DB_PATH`を設定して起動します。[LAN起動手順](lan-device-testing.md)を参照してください。

料理判定モデルの既定配置:

```text
server-side/models/food_detector/csatv2-v2/
├── config.json
├── model.safetensors
└── source.txt
```

モデルは約43MBでGit対象外です。別の配置先を使う場合はダウンロードCLIの`--model-dir`と起動時の`MOGUCHO_FOOD_MODEL_DIR`を合わせます。モデルを未取得・破損・依存未導入の場合は、判定を省略せず解析全体を未準備にします。healthの`model_loaded`は材料モデルと料理判定モデルの両方が準備できた場合だけtrueです。推薦・料理詳細は引き続きモデル不要です。

API起動時・解析時の自動ダウンロードはありません。モデルは起動時に1回だけCPUへ読み込み、画像は外部サービスへ送らずメモリー内で判定します。

## 追加モデルの出典

- [mrdbourke/food-not-food-classifier-csatv2-v2](https://huggingface.co/mrdbourke/food-not-food-classifier-csatv2-v2)
- ライセンス: Apache-2.0
- 固定リビジョン: `a2b248a8a4de4bb788be17d5a54334f06a839e4f`
- アーキテクチャ: `csatv2.r512_in1k`、入力512px、ラベル順は`food_or_drink`・`not_food_or_drink`
- 重み: 42,906,240バイト、SHA-256 `cb2ba0542d0d3518b7255942b4b120033911a480b09932da8b3a3b4d1d0a7fb4`

公開元の使い方に従い、2クラスのうち食べ物側が高いときだけ許可します。新たな精度保証や独自の校正済み確率という意味ではありません。写真の写り方や対象による誤判定はあり得ます。食べ物と判定されても55材料の範囲で材料を確認できない場合は登録できません。

## 確認

サーバーの回帰テスト274件、実機の回帰テスト53件、Android単体14件が成功しました。通常の回帰実行では実サーバー専用の3件をスキップしています。Debug・ReleaseビルドとLint（エラー0件）も成功しました。

Pixel 5a（Android 14）の実サーバー試験でも、非料理写真を送ると登録画面へ進まず0XPのまま、その後に料理写真を送ると正常に保存して10XPになり、再度非料理を送っても既存の食事1件と10XPが変わらないことを確認しました。端末の通常版の履歴には試験データを書き込まず、別IDの試験アプリを使用しました。

この明示試験は、`-PmoguchoDeviceTest=true`でビルドした試験アプリとテストAPKを導入し、`cache/food.jpg`・`cache/not-food.jpg`へ検証写真を配置した上で実行できます。

```bash
adb -s <端末ID> shell am instrument -w -r -e class com.example.device_side.RealNonFoodFlowTest -e liveNonFoodServerName <サーバー名> com.example.device_side.devicetest.test/androidx.test.runner.AndroidJUnitRunner
```

実モデルと実DBのAPI試験で、料理写真は200、犬の写真・白紙・黒一色の画像は422 `NOT_FOOD_IMAGE`となり、DBが変更されないことを確認しました。料理判定モデルのCPU推論はこのPCで写真1枚約50msでした（材料推論・通信とは別の単発測定）。これは限定した写真の動作確認で、精度評価ではありません。

料理写真は既存の[Wikimedia Commonsのカレー写真（CC0）](https://commons.wikimedia.org/wiki/File:Beef_curry_rice_003.jpg)、非料理写真は[PyTorch Hubの犬のサンプル](https://github.com/pytorch/hub/blob/master/images/dog.jpg)を使いました。写真と試験結果は`server-side/data/non-food-validation/`にあり、Git対象外です。

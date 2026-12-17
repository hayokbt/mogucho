# B → C / A: 推論とモデルの契約

基本設計v1.2 pp.6–7、役割分担v1.2 p.3が根拠です。`ml/src/food_ml/`に実装済みです（モデル v1.0.0 を2026-12-09、v1.1.0 を2026-12-13に提供）。

```python
# 担当Bがml/src/food_ml/へ実装し、Cがサーバーへ統合する。
predict(image: PIL.Image.Image) -> PredictionResult

IngredientPrediction = {
    "ingredient_id": str,
    "confidence": float,
    "estimated_weight_g": float,
}
PredictionResult = {
    "model_version": str,
    "dish_name": str | None,
    "dish_confidence": float | None,
    "estimated_total_weight_g": float,
    "unidentified_weight_g": float,
    "ingredients": list[IngredientPrediction],
}
```

- 入力はRGB食事画像1枚。深度・複数方向撮影・専用機材は必須にしません。
- Bが前処理・スコアの閾値・重量非負化・逆変換を行い、Cへ生テンソルを渡しません。
- `estimated_total_weight_g`は出力する材料重量の合計＋`unidentified_weight_g`です。未知の全材料を検出できる保証ではありません。
- `confidence`は存在スコアで、重量精度の確率ではありません。
- 料理名分類は追加教師データと実装範囲が未決。推定できないときは料理名・スコアをnullにします。
- Bは栄養計算・DBアクセスを行いません。Cが食品対応・栄養・警告を付与します。2026-12-15の[価格・予算廃止](../price-budget-removal.md)により、価格の付与は終了する方針です。MLのコード・55ラベル・モデル一式・6項目の出力契約は変更しません。

## 使い方（サーバー側）

```python
import food_ml

food_ml.load_model("server-side/models/ingredient_model/v1.1.0")  # 起動時（lifespan）に1回
food_ml.is_model_loaded()      # /health 用
food_ml.get_model_version()    # "1.1.0"
result = food_ml.predict(image)  # PIL.Image.Image → PredictionResult
```

- `load_model`を呼ばずに`predict`した場合は、環境変数`FOOD_ML_MODEL_DIR`のフォルダから読み込みます。どちらもなければ`RuntimeError`です。
- モデルがない環境での接続確認用に、固定値を返す`food_ml.predict_dummy(image)`を残しています（`model_version`は`0.0.0-dummy`）。
- GPUがあればGPU、なければCPUで動きます。`load_model(フォルダ, device="cpu")`でCPUに固定できます。
- v1.1.0 は3つのモデル（ResNet50 1つ、EfficientNetV2-S 2つ）の答えを平均します。重みは約260MB、学習PCのCPUで1枚約240msです。読み込みは起動時に1回だけ行ってください。
- 縦長の画像は90度回して横長にしてから推論します（学習画像が横長のため）。
- `ingredients`は判定閾値を超えた材料だけを、存在スコアの高い順に返します。重さは小数1桁のgです。
- **`unidentified_weight_g`の意味**: 対象55種以外の「その他」の重さに加えて、**閾値未満で出力しなかった材料の推定重量も含みます**（keep_all方式）。総重量の精度を保つためです。`estimated_total_weight_g`＝`ingredients`の重さ合計＋`unidentified_weight_g`は常に成り立ちます。
  - v1.1.0 から、出力しなかった材料の重さは「存在スコア × その材料がのっていたときの推定重量」で見積もります（スコアが低い材料はほとんど足されません）。

## 同一版の受け渡し

| 成果物 | 内容 |
| --- | --- |
| `model_weights.pth` | PyTorch state_dict |
| `model_config.json` | モデル構造・版・画像サイズ・正規化・閾値・重量変換 |
| `ingredient_labels.json` | 出力インデックスから安定材料IDへの対応 |
| Git内の`ml/` | モデル定義・推論コード・依存とロック |
| 復元・評価メモ | CPU復元手順、材料一覧、F1・重量MAE・対応率・除外理由 |

配置: `server-side/models/ingredient_model/v<版>/`（v1.1.0 なら`v1.1.0/`）。重み・設定・ラベルはまとめて別途共有し、通常Gitには格納しません。v1.0.0（ResNet50、材料55種）を2026-12-09、v1.1.0（3モデルの平均、材料55種）を2026-12-13に提供。CPUでの復元・推論は`ml/`で `uv run scripts/try_predict.py --model-dir <フォルダ> --image <画像> --cpu` で確認できます。

Cが起動時に一度読み込み、`eval()`・`inference_mode()`・CPU復元を基本とします。ラベル数と出力次元、材料IDとDB、モデル版を照合してください。学習データ全体なしで復元可能にします。Aも最終結合時に自分のPCへ同じモデルとマスターを配置します。

2026-12-17: サーバーは任意の`inference` extraでCPU推論依存を導入し、`PYTHONPATH=../ml/src`でGit内のコードを参照します。モデル指定時のlifespanで`food_ml.inference.IngredientPredictor(..., device="cpu")`をアプリごとに1度生成し、グローバルな自動ロード経路を使いません。未指定時はMLをインポートせず、PyTorchなしで起動できます。配置不備・依存未導入・不整合・読込失敗でも起動を続け、healthはfalse/null、解析は503 `MODEL_NOT_READY`です。ダミーへの切替はありません。

起動時に既存カタログの55ID/index・ラベル版v1・出力数・読込後モデル版とID、RGB・実ML前処理定数（サイズ/正規化）・重量単位を照合します。DBとのID照合は解析時に行い、不一致は503 `DATABASE_NOT_READY`です。MLは`eval()`・`inference_mode()`で推論し、サーバーは同時推論を直列化、出力の6項目・有限値・非負重量・材料重複・総重量・モデル版・材料IDを検証します。推論出力の契約違反は500です。画像はサーバーで構造/全画素を検査し、EXIF方向を適用したRGBを渡します。具体的な起動手順は[サーバーREADME](../../server-side/README.md#任意のcpuモデル接続)を参照してください。

## モデルの更新

- 開発期限までに、精度を上げた版（v1.1.0 など）に差し替えることがあります。
- 差し替えても、`predict`の呼び方・戻り値の形・材料ID（`ingredient_labels.json`の55種、label v1）は変えません。新しい版のフォルダ（3ファイル一式）を置き、`load_model`に渡すフォルダを切り替えるだけです。
- モデル構造を変えたときは`ml/`のコードも更新するので、`git pull`も必要です（事前に連絡します）。
- **v1.1.0 は構造が変わりました**（EfficientNetV2-S と、いくつかのモデルの平均に対応）。v1.1.0 を使うには、このPRを取り込んだ`ml/`が必要です。v1.0.0 のフォルダも、新しい`ml/`でそのまま読み込めます。
- 材料IDを増やす・変える場合はCの材料マスターに影響するため、事前に相談します。

## 評価

Nutrition5kの公式testは維持し、検証はtrainから皿単位で分離します。増分スキャンや同じ皿の画像を跨いで混在させません。GT_Mensa_2025は学習・閾値調整・モデル選択に使わず、最終外部評価専用です。

材料認識Precision/Recall/F1、材料別重量MAE・RMSE、誤検出した材料の重さ、総重量MAE、推論時間を記録し、単純な重量ベースラインと比較します。版の選択は val（交差検証）だけで行い、test と GT_Mensa_2025 は版を決めた後に1回だけ測ります。結果は[Bの作業メモ](../owners/B-ml.md)。外部評価では食品項目と内部材料の粒度の違いを確認し、調理状態・対象食品・飲料・総重量の範囲を統一します。比較不能な項目の件数・理由と対応率を報告します。合格の数値目標は未決です。

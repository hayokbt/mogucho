# B → C / A: 推論とモデルの契約

基本設計v1.1 pp.6–7、役割分担v1.1 p.3が根拠です。下記は共有する型の設計であり、実行可能な推論関数はまだありません。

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
- Bは栄養計算・価格計算・DBアクセスを行いません。Cが食品対応・栄養・価格・警告を付与します。

## 同一版の受け渡し

| 成果物 | 内容 |
| --- | --- |
| `model_weights.pth` | PyTorch state_dict |
| `model_config.json` | モデル構造・版・画像サイズ・正規化・閾値・重量変換 |
| `ingredient_labels.json` | 出力インデックスから安定材料IDへの対応 |
| Git内の`ml/` | モデル定義・推論コード・依存とロック |
| 復元・評価メモ | CPU復元手順、材料一覧、F1・重量MAE・対応率・除外理由 |

配置例: `server-side/models/ingredient_model/v1.0.0/`。版名は例です。重み・設定・ラベルはまとめて別途共有し、通常Gitには格納しません。現段階では3ファイルとも未提供です。

Cが起動時に一度読み込み、`eval()`・`inference_mode()`・CPU復元を基本とします。ラベル数と出力次元、材料IDとDB、モデル版を照合してください。学習データ全体なしで復元可能にします。Aも最終結合時に自分のPCへ同じモデルとマスターを配置します。

`ml/`とサーバーのパッケージ依存・インポート方法は、機能コード作成時にB/Cで確定します。ひな形サーバーはMLコードをインポートしないため、PyTorchなしで起動できます。

## 評価

Nutrition5kの公式testは維持し、検証はtrainから皿単位で分離します。増分スキャンや同じ皿の画像を跨いで混在させません。GT_Mensa_2025は学習・閾値調整・モデル選択に使わず、最終外部評価専用です。

材料認識Precision/Recall/F1、材料別重量MAE、総重量MAE、推論時間を記録し、単純な重量ベースラインと比較します。外部評価では食品項目と内部材料の粒度の違いを確認し、調理状態・対象食品・飲料・総重量の範囲を統一します。比較不能な項目の件数・理由と対応率を報告します。合格の数値目標は未決です。

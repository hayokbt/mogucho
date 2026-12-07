"""担当B（Cと連携）: 実装予定。

predict(image: PIL.Image.Image) -> PredictionResultを実装する。
前処理・閾値・非負化・逆変換後、材料ID・存在スコア・g重量を返す。
総重量=出力材料重量合計+その他重量。料理名分類不可時はname/confidenceともnull。
栄養・価格計算・DBアクセスは実装しない。契約はdocs/contracts/ml.md参照。
機能コードはまだ実装しない。
"""

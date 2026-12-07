"""担当C（Bと連携）: 実装予定。

Bのpredict(PIL.Image.Image) -> PredictionResultを呼び出すアダプター。
lifespanで一度モデルを復元。CPUを基本とし、版・ラベル数・材料IDを照合する。
推論ロジックはml/src/food_ml/inference.pyにBが実装する。
学習データなしで起動できる構成にする。統合・パッケージ接続方法はBと合意する。
機能コードはまだ実装しない。
"""

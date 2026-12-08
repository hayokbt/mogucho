"""担当C: 実装予定。

POST /api/v1/meals/analyze。JPEG/PNGをmultipartのimageで受信する。
画像上限10MB・形式・破損を検証し、推論→栄養・価格計算を呼ぶ。
解析IDを発行する。画像・解析結果・利用者情報は永続保存しない。
基本設計v1.2 p.4、docs/contracts/api.md参照。ルートはまだ登録しない。
機能コードはまだ実装しない。
"""

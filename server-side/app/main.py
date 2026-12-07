"""担当C: 起動の入口。API・モデル・DBの統合をここから行う。"""

from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(
    title="もぐちょ 開発用サーバー",
    version="0.1.0",
    description="初期ひな形。起動確認用healthのみ実装。解析・推薦・DB・推論は未実装。",
)
app.include_router(health_router, prefix="/api/v1")

# TODO(C): lifespanでモデルを一度読み込み、DB・材料ID・ラベル数を検証する。
# TODO(C): meals / recommendations / recipesの実装後、routerを追加する。
# TODO(C): 入力検証・例外を共通エラー形式へ変換する。
# 画像・利用者プロフィール・食事履歴をサーバーに永続保存しない。

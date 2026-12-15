"""APIの起動口。初期化・例外・型公開は各モジュールへ委譲する。"""
from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.recipes import router as recipes_router
from app.config import Settings
from app.error_handlers import install_exception_handlers
from app.openapi import install_contract_schema


def create_app(settings: Settings | None = None) -> FastAPI:
    application = FastAPI(
        title="もぐちょ 開発用サーバー", version="0.3.0",
        description="食品・価格・料理マスターと計算を実装。health・料理詳細を公開。画像解析・推薦・ML統合は後続。",
    )
    application.state.settings = settings or Settings.from_env()
    application.include_router(health_router, prefix="/api/v1")
    application.include_router(recipes_router, prefix="/api/v1")
    install_exception_handlers(application)
    install_contract_schema(application)
    return application


app = create_app()

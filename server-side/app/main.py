"""APIの起動口。初期化・例外・型公開は各モジュールへ委譲する。"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool

from app.api.health import router as health_router
from app.api.meals import router as meals_router
from app.api.recipes import router as recipes_router
from app.api.recommendations import router as recommendations_router
from app.config import Settings
from app.error_handlers import install_exception_handlers
from app.openapi import install_contract_schema
from app.services.inference import InferenceService
from app.services.lan import LanAdvertisement


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await run_in_threadpool(app.state.inference.load, app.state.settings.model_directory,
                                app.state.settings.food_model_directory)
        advertisement = None
        try:
            if app.state.settings.lan_port is not None:
                advertisement = LanAdvertisement(app.state.settings.lan_port, app.state.settings.lan_service_name)
                advertisement.start()
            yield
        finally:
            if advertisement is not None:
                await run_in_threadpool(advertisement.close)
            app.state.inference.close()

    application = FastAPI(
        title="もぐちょ サーバー", version="0.4.0", lifespan=lifespan,
        description="画像から材料・栄養を解析し、栄養マスターから料理を推薦します。画像・結果は永続保存しません。",
    )
    application.state.settings = settings or Settings.from_env()
    application.state.inference = InferenceService()
    application.include_router(health_router, prefix="/api/v1")
    application.include_router(recipes_router, prefix="/api/v1")
    application.include_router(meals_router, prefix="/api/v1")
    application.include_router(recommendations_router, prefix="/api/v1")
    install_exception_handlers(application)
    install_contract_schema(application)
    return application


app = create_app()

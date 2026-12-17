"""DBの有無を確認する。DBの自動生成・ML読込は行わない。"""
from fastapi import APIRouter, Request

from app.database.connection import database_is_ready
from app.schemas.errors import ErrorResponse
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, responses={500: {"model": ErrorResponse}})
def health(request: Request) -> HealthResponse:
    ready = database_is_ready(request.app.state.settings.database_path)
    version = request.app.state.inference.model_version
    loaded = version is not None
    status = "ok" if ready and loaded else "degraded" if ready or loaded else "scaffold"
    return HealthResponse(status=status, model_loaded=loaded, database_ready=ready, model_version=version)

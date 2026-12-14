"""DBの有無を確認する。DBの自動生成・ML読込は行わない。"""
from fastapi import APIRouter, Request

from app.database.connection import database_is_ready
from app.schemas.errors import ErrorResponse
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, responses={500: {"model": ErrorResponse}})
def health(request: Request) -> HealthResponse:
    ready = database_is_ready(request.app.state.settings.database_path)
    return HealthResponse(status="degraded" if ready else "scaffold",
                          model_loaded=False, database_ready=ready, model_version=None)

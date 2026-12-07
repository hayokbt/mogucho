"""担当C: プロセスの起動確認。モデル・DBの準備完了を表すものではない。"""

from fastapi import APIRouter

from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """ひな形の起動を知らせ、モデルとDBが未準備であることを明示する。"""
    return HealthResponse(
        status="scaffold",
        model_loaded=False,
        database_ready=False,
        model_version=None,
    )

"""栄養目標に近づく料理の組合せを、保存やML呼出しなしで返す。"""
from fastapi import APIRouter, Request

from app.schemas.errors import ErrorResponse
from app.schemas.recommendations import RecommendationRequest, RecommendationResponse
from app.services.recommendation import recommend

router = APIRouter(tags=["recommendations"])


@router.post("/recommendations", response_model=RecommendationResponse,
             responses={code: {"model": ErrorResponse} for code in (422, 500, 503)})
def recommendations(payload: RecommendationRequest, request: Request) -> RecommendationResponse:
    return recommend(request.app.state.settings.database_path, payload)

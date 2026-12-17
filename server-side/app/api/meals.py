"""画像1枚を受信し、永続保存せず材料・栄養の解析結果を返す。"""
from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from app.schemas.errors import ErrorResponse
from app.schemas.meals import MealAnalysisResponse
from app.services.analysis import analyze_image
from app.services.images import receive_image

router = APIRouter(tags=["meals"])


@router.post("/meals/analyze", response_model=MealAnalysisResponse,
             responses={code: {"model": ErrorResponse} for code in (400, 413, 415, 422, 500, 503)},
             openapi_extra={"requestBody": {"required": True, "content": {
                 "multipart/form-data": {"schema": {"type": "object", "additionalProperties": False,
                     "required": ["image"], "properties": {"image": {"type": "string", "format": "binary",
                     "description": "JPEG/PNGを1枚。10,000,000バイト、25,000,000画素以下。"}}}}}}})
async def analyze(request: Request) -> MealAnalysisResponse:
    data, image_format = await receive_image(request)
    return await run_in_threadpool(analyze_image, request.app.state.settings.database_path,
                                   request.app.state.inference, data, image_format)

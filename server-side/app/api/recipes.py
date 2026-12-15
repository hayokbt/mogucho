"""有効な1人前料理の栄養・推定材料費・外部URLを返す。"""
from typing import Annotated

from fastapi import APIRouter, Path, Request

from app.schemas.errors import ErrorResponse
from app.schemas.recipes import RecipeDetailResponse
from app.services.recipes import get_recipe_detail

router = APIRouter(tags=["recipes"])


@router.get("/recipes/{recipe_id}", response_model=RecipeDetailResponse,
            responses={code: {"model": ErrorResponse} for code in (404, 422, 500, 503)})
def recipe_detail(request: Request, recipe_id: Annotated[str, Path(min_length=1, max_length=128)]) -> RecipeDetailResponse:
    return get_recipe_detail(request.app.state.settings.database_path, recipe_id)

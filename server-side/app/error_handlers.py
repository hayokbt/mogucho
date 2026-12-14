"""エラー応答を統一し、入力や内部例外の内容を応答へ露出しない。"""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.schemas.errors import ApiError, ErrorDetail, ErrorResponse


def _response(code: str, message: str, status: int, headers=None) -> JSONResponse:
    payload = ErrorResponse(error=ErrorDetail(code=code, message=message))
    return JSONResponse(payload.model_dump(mode="json"), status_code=status, headers=headers)


def install_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(_request: Request, exc: ApiError):
        return _response(exc.code, exc.message, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, _exc: RequestValidationError):
        return _response("VALIDATION_ERROR", "入力内容を確認してください。", 422)

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException):
        code, message = {
            404: ("NOT_FOUND", "指定されたAPIが見つかりません。"),
            405: ("METHOD_NOT_ALLOWED", "このメソッドは使用できません。"),
        }.get(exc.status_code, ("HTTP_ERROR", "リクエストを処理できませんでした。"))
        return _response(code, message, exc.status_code, exc.headers)

    @app.exception_handler(Exception)
    async def internal_error(_request: Request, _exc: Exception):
        return _response("INTERNAL_ERROR", "内部エラーが発生しました。", 500)

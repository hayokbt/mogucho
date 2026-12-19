"""共通エラーの型とHTTP状態。個別APIはApiErrorで返す。"""
from typing import Literal

from app.schemas.common import ContractModel, NonEmptyString

ErrorCode = Literal[
    "INVALID_IMAGE", "RECIPE_NOT_FOUND", "IMAGE_TOO_LARGE", "UNSUPPORTED_IMAGE_TYPE",
    "VALIDATION_ERROR", "INTERNAL_ERROR", "MODEL_NOT_READY", "DATABASE_NOT_READY",
    "NOT_FOUND", "METHOD_NOT_ALLOWED", "HTTP_ERROR",
    "NOT_FOOD_IMAGE", "FOOD_NOT_RECOGNIZED",
]
ERROR_STATUS: dict[str, int] = {
    "INVALID_IMAGE": 400, "RECIPE_NOT_FOUND": 404, "IMAGE_TOO_LARGE": 413,
    "UNSUPPORTED_IMAGE_TYPE": 415, "VALIDATION_ERROR": 422, "INTERNAL_ERROR": 500,
    "MODEL_NOT_READY": 503, "DATABASE_NOT_READY": 503,
    "NOT_FOUND": 404, "METHOD_NOT_ALLOWED": 405,
    "NOT_FOOD_IMAGE": 422, "FOOD_NOT_RECOGNIZED": 422,
}


class ErrorDetail(ContractModel):
    code: ErrorCode
    message: NonEmptyString


class ErrorResponse(ContractModel):
    error: ErrorDetail


class ApiError(Exception):
    def __init__(self, code: ErrorCode, message: str):
        if code not in ERROR_STATUS:
            raise ValueError(f"ApiErrorに使用できないcodeです: {code}")
        self.code = code
        self.status_code = ERROR_STATUS[code]
        self.message = message
        super().__init__(message)

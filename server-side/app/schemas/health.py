"""担当C: 起動確認用の暫定応答。業務API実装時に状態一覧をAと合意する。"""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["scaffold"]
    model_loaded: bool
    database_ready: bool
    model_version: str | None

"""プロセスと依存データの準備状態。"""
from typing import Literal, Self

from pydantic import model_validator

from app.schemas.common import ContractModel, NonEmptyString


class HealthResponse(ContractModel):
    status: Literal["scaffold", "degraded", "ok"]
    model_loaded: bool
    database_ready: bool
    model_version: NonEmptyString | None

    @model_validator(mode="after")
    def consistent_readiness(self) -> Self:
        if self.model_loaded != (self.model_version is not None):
            raise ValueError("モデルの読込状態と版が一致しません")
        expected = "ok" if self.model_loaded and self.database_ready else (
            "degraded" if self.model_loaded or self.database_ready else "scaffold")
        if self.status != expected:
            raise ValueError("statusとモデル/DBの準備状態が一致しません")
        return self

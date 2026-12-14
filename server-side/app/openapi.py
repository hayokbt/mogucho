"""未公開の業務APIも、型定義はOpenAPI componentsから確認できる。"""
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from pydantic.json_schema import models_json_schema

from app.schemas import CONTRACT_MODELS


def install_contract_schema(app: FastAPI) -> None:
    def openapi():
        if app.openapi_schema is None:
            schema = get_openapi(title=app.title, version=app.version,
                                 description=app.description, routes=app.routes)
            _, contracts = models_json_schema(
                [(model, "validation") for model in CONTRACT_MODELS],
                ref_template="#/components/schemas/{model}")
            schema.setdefault("components", {}).setdefault("schemas", {}).update(contracts.get("$defs", {}))
            app.openapi_schema = schema
        return app.openapi_schema
    app.openapi = openapi

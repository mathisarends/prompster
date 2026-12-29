from fastapi import FastAPI
from fastapi.routing import APIRoute
from pydantic.json_schema import JsonSchemaValue

from backend.shared.authentication import TokenType

_CALLBACKS = {"auth.google_callback", "auth.spotify_login_callback"}


def configure_openapi(
    app: FastAPI, *, required: dict[str, TokenType], cookies: dict[TokenType, str]
) -> None:
    for route in app.routes:
        if isinstance(route, APIRoute) and route.operation_id in _CALLBACKS:
            route.include_in_schema = False
    document = app.openapi()
    if required:
        components = document.setdefault("components", {})
        schemes = components.setdefault("securitySchemes", {})
        for kind in sorted(set(required.values())):
            schemes[kind.value] = {
                "type": "apiKey",
                "in": "cookie",
                "name": cookies[kind],
            }
    for path in document["paths"].values():
        for operation in path.values():
            if kind := required.get(operation["operationId"]):
                operation["security"] = [{kind.value: []}]
            _responses(operation)


def _responses(operation: JsonSchemaValue) -> None:
    responses = operation["responses"]
    responses.setdefault(
        "500",
        {
            "description": "Internal server error",
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/Problem"}}
            },
        },
    )
    for status, response in responses.items():
        if int(status) >= 400:
            response["content"] = {
                "application/problem+json": response["content"]["application/json"]
            }
    if "307" in responses:
        redirect = responses["307"]
        redirect.pop("content", None)
        redirect["headers"] = {
            "Location": {"schema": {"type": "string", "format": "uri"}}
        }
    if operation["operationId"] == "session.export_pdf":
        pdf = responses["200"]
        pdf["content"] = {
            "application/pdf": {"schema": {"type": "string", "format": "binary"}}
        }
        pdf["headers"] = {"Content-Disposition": {"schema": {"type": "string"}}}

from canon import Application
from canon.integrations.fastapi import create_app as asgi_app
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic.json_schema import JsonSchemaValue
from starlette.routing import Route

from backend.env import EnvSettings
from backend.features.auth.infrastructure import AuthSettings
from backend.presentation.authentication import SocketAuthentication
from backend.presentation.http import configure_http
from backend.shared.authentication import TokenType


def create_app(api: Application) -> FastAPI:
    env = EnvSettings()
    app = _http_app(api, AuthSettings())
    if env.is_prod:
        _disable_docs(app)
    app.add_middleware(SocketAuthentication, env=env)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=env.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    return app


def default_openapi(api: Application) -> JsonSchemaValue:
    return _http_app(api, AuthSettings.model_construct()).openapi()


def _http_app(api: Application, auth: AuthSettings) -> FastAPI:
    app = asgi_app(api, workers=False)
    configure_http(
        app,
        api,
        cookies={
            TokenType.ACCESS: auth.access_token_cookie_name,
            TokenType.REFRESH: auth.jwt_refresh_token_cookie_name,
        },
    )
    return app


def _disable_docs(app: FastAPI) -> None:
    docs = {
        app.openapi_url,
        app.docs_url,
        app.redoc_url,
        app.swagger_ui_oauth2_redirect_url,
    }
    app.router.routes[:] = [
        route
        for route in app.routes
        if not (isinstance(route, Route) and route.path in docs)
    ]
    app.openapi_url = None
    app.docs_url = None
    app.redoc_url = None
    app.swagger_ui_oauth2_redirect_url = None

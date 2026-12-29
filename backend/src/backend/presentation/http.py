import logging
import re
from dataclasses import asdict
from uuid import uuid4

from canon import Application
from canon.execution.wire import invalid_input
from canon.logging import log_context
from canon.observation import activate
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.presentation.authentication import (
    AUTHENTICATION_REQUIRED_ERROR,
    Authentication,
    AuthenticationRequiredError,
    CookieIdentity,
)
from backend.presentation.openapi import configure_openapi
from backend.shared.authentication import TokenType

logger = logging.getLogger(__name__)

_PROBLEM = "application/problem+json"
_REQUEST_ID = "X-Request-ID"


def configure_http(
    app: FastAPI, api: Application, *, cookies: dict[TokenType, str]
) -> None:
    required: dict[str, TokenType] = {}
    for method in api.plan.methods:
        for check in method.checks:
            if check.gate is Authentication.signed_in:
                required[method.name] = TokenType.ACCESS
            elif check.gate is Authentication.refreshing_session:
                required[method.name] = TokenType.REFRESH
    configure_openapi(app, required=required, cookies=cookies)

    async def invalid_request(request: Request, _error: Exception) -> JSONResponse:
        problem = invalid_input()
        route = request.scope.get("route")
        operation = route.operation_id if isinstance(route, APIRoute) else None
        if operation and operation in required:
            identity = await request.app.state.canon.container.get(CookieIdentity)
            try:
                if required[operation] == TokenType.ACCESS:
                    identity.access(request.cookies)
                else:
                    identity.refresh(request.cookies)
            except AuthenticationRequiredError as error:
                problem = AUTHENTICATION_REQUIRED_ERROR.render(error)
        with log_context(operation=operation, transport="http", outcome=problem.code):
            logger.warning("operation.completed")
        return JSONResponse(
            asdict(problem), status_code=problem.status, media_type=_PROBLEM
        )

    app.add_exception_handler(RequestValidationError, invalid_request)
    app.add_exception_handler(status.HTTP_400_BAD_REQUEST, invalid_request)
    app.add_middleware(_RequestContext)


class _RequestContext:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        headers = MutableHeaders(scope=scope)
        request_id = headers.get(_REQUEST_ID, "")
        if not re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", request_id):
            request_id = uuid4().hex
        headers[_REQUEST_ID] = request_id

        async def respond(message: Message) -> None:
            if message["type"] == "http.response.start":
                outgoing = MutableHeaders(scope=message)
                outgoing[_REQUEST_ID] = request_id
                if message["status"] >= 400 and isinstance(
                    scope.get("route"), APIRoute
                ):
                    if outgoing.get("content-type") == "application/json":
                        outgoing["Content-Type"] = _PROBLEM
                    if outgoing.get("www-authenticate") == "Bearer":
                        del outgoing["www-authenticate"]
            await send(message)

        runtime = scope["app"].state.canon
        with activate(runtime.observers), log_context(request_id=request_id):
            await self._app(scope, receive, respond)

import asyncio
from dataclasses import asdict
from datetime import UTC, datetime

from canon.errors import Problem
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send
from starlette.websockets import WebSocket

from backend.env import EnvSettings
from backend.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
    FORBIDDEN_ORIGIN_ERROR,
    AuthenticationRequiredError,
    ForbiddenOriginError,
)
from backend.presentation.authentication.gate import (
    CookieIdentity,
    socket_identity,
)


class SocketAuthentication:
    def __init__(self, app: ASGIApp, *, env: EnvSettings) -> None:
        self._app = app
        self._origins = env.allowed_origins

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "websocket":
            await self._app(scope, receive, send)
            return
        socket = WebSocket(scope, receive, send)
        if socket.headers.get("origin") not in self._origins:
            await _deny(socket, FORBIDDEN_ORIGIN_ERROR.describe(ForbiddenOriginError))
            return
        identity = await socket.app.state.canon.container.get(CookieIdentity)
        try:
            user = identity.access(socket)
        except AuthenticationRequiredError as error:
            await _deny(socket, AUTHENTICATION_REQUIRED_ERROR.render(error))
            return

        remaining = user.access_expires_at - datetime.now(UTC)
        expires = asyncio.timeout(remaining.total_seconds())
        try:
            with socket_identity.set(user):
                async with expires:
                    await self._app(scope, receive, send)
        except TimeoutError:
            if not expires.expired():
                raise
            await send(
                {
                    "type": "websocket.close",
                    "code": 4401,
                    "reason": "credentials_expired",
                }
            )


async def _deny(socket: WebSocket, problem: Problem) -> None:
    if "websocket.http.response" in socket.scope.get("extensions", {}):
        response = JSONResponse(
            asdict(problem),
            status_code=problem.status,
            media_type="application/problem+json",
        )
        await socket.send_denial_response(response)
    else:
        await socket.close(code=1008)

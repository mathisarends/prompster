from fastapi import WebSocket
from fastapi_canon import Inject
from fastapi_canon.integrations.websockets import RpcConnectionExpiry, WebSocketPolicy

from backend.env import EnvSettings
from backend.features.auth.presentation.authentication.cookies import (
    AuthCookieSettings,
    authenticate_by_access_cookie,
)
from backend.features.auth.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
    FORBIDDEN_ORIGIN_ERROR,
    ForbiddenOriginError,
)
from backend.shared.authentication import AuthenticatedUser, TokenIssuer


async def _authenticate_connection(
    websocket: WebSocket,
    cookie_settings: Inject[AuthCookieSettings],
    token_issuer: Inject[TokenIssuer],
    env: Inject[EnvSettings],
) -> AuthenticatedUser:
    _reject_cross_site_hijacking(websocket, env)
    return authenticate_by_access_cookie(websocket, cookie_settings, token_issuer)


def _reject_cross_site_hijacking(websocket: WebSocket, env: EnvSettings) -> None:
    if websocket.headers.get("origin") not in env.allowed_origins:
        raise ForbiddenOriginError


async def _expire_connection_with_access_cookie(
    user: Inject[AuthenticatedUser],
) -> RpcConnectionExpiry:
    return RpcConnectionExpiry(user.access_expires_at.timestamp())


AUTHENTICATED_WEBSOCKET = WebSocketPolicy(
    context=_expire_connection_with_access_cookie,
    hooks=(_authenticate_connection,),
    rejects=(AUTHENTICATION_REQUIRED_ERROR, FORBIDDEN_ORIGIN_ERROR),
)

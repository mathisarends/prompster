from fastapi import WebSocket
from fastapi_canon import Inject
from fastapi_canon.integrations.websockets import RpcConnectionExpiry, WebSocketPolicy

from backend.env import EnvSettings
from backend.features.auth.presentation.authentication.cookies import (
    AuthCookieSettings,
    authenticate_access,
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
    # Browsers send cookies on cross-site handshakes and CORS does not cover
    # WebSockets, so the Origin allowlist is the guard against socket hijacking.
    if websocket.headers.get("origin") not in env.allowed_origins:
        raise ForbiddenOriginError
    return authenticate_access(websocket, cookie_settings, token_issuer)


async def _connection_expiry(
    user: Inject[AuthenticatedUser],
) -> RpcConnectionExpiry:
    # Canon closes the socket with `credentials_expired` when the access cookie
    # expires; the client's next stream renews the cookie on a new socket.
    return RpcConnectionExpiry(user.expires_at.timestamp())


AUTHENTICATED_WEBSOCKET = WebSocketPolicy(
    context=_connection_expiry,
    hooks=(_authenticate_connection,),
    rejects=(AUTHENTICATION_REQUIRED_ERROR, FORBIDDEN_ORIGIN_ERROR),
)

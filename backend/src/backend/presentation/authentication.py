from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, WebSocket, status
from fastapi_canon import Error, Inject
from fastapi_canon.integrations.websockets import (
    RpcConnectionExpiry,
    WebSocketPolicy,
)
from starlette.requests import HTTPConnection

from backend.env import EnvSettings
from backend.shared.authentication import (
    SessionExpiredError,
    SessionInvalidError,
    TokenIssuer,
    TokenPayload,
    TokenType,
)


class AuthenticationRequiredError(Exception):
    """Raised when an HTTP request has no usable authentication session."""


class ForbiddenOriginError(Exception):
    """Raised when a WebSocket handshake comes from an origin outside the allowlist."""


AUTHENTICATION_REQUIRED_ERROR = Error(
    AuthenticationRequiredError,
    status=status.HTTP_401_UNAUTHORIZED,
    code="authentication_required",
)
_FORBIDDEN_ORIGIN_ERROR = Error(
    ForbiddenOriginError,
    status=status.HTTP_403_FORBIDDEN,
    code="forbidden_origin",
)


type SameSitePolicy = Literal["lax", "strict", "none"]


@dataclass(frozen=True, slots=True)
class AuthCookieSettings:
    access_token_name: str
    refresh_token_name: str
    access_token_max_age_seconds: int
    refresh_token_max_age_seconds: int
    same_site_dev: SameSitePolicy
    same_site_prod: SameSitePolicy


@dataclass(frozen=True, slots=True)
class AuthenticatedConnection:
    """The user behind an accepted WebSocket and when their access cookie expires."""

    user_id: UUID
    expires_at: datetime


def get_authenticated_user_id(
    payload: Annotated[TokenPayload, Depends(_get_access_token_payload)],
) -> UUID:
    return payload.user_id


def _get_cookie_token_payload(
    conn: HTTPConnection,
    token_issuer: TokenIssuer,
    *,
    cookie_name: str,
    expected_type: TokenType,
) -> TokenPayload:
    token = conn.cookies.get(cookie_name)
    if not token:
        raise AuthenticationRequiredError

    try:
        return token_issuer.validate(token, expected_type=expected_type)
    except (SessionExpiredError, SessionInvalidError) as exc:
        raise AuthenticationRequiredError from exc


def _get_access_token_payload(
    conn: HTTPConnection,
    cookie_settings: Inject[AuthCookieSettings],
    token_issuer: Inject[TokenIssuer],
) -> TokenPayload:
    return _get_cookie_token_payload(
        conn,
        token_issuer,
        cookie_name=cookie_settings.access_token_name,
        expected_type=TokenType.ACCESS,
    )


def _get_refresh_token_payload(
    conn: HTTPConnection,
    cookie_settings: Inject[AuthCookieSettings],
    token_issuer: Inject[TokenIssuer],
) -> TokenPayload:
    return _get_cookie_token_payload(
        conn,
        token_issuer,
        cookie_name=cookie_settings.refresh_token_name,
        expected_type=TokenType.REFRESH,
    )


def _get_refresh_authenticated_user_id(
    payload: Annotated[TokenPayload, Depends(_get_refresh_token_payload)],
) -> UUID:
    return payload.user_id


AuthenticatedUserId = Annotated[UUID, Depends(get_authenticated_user_id)]
RefreshAuthenticatedUserId = Annotated[
    UUID,
    Depends(_get_refresh_authenticated_user_id),
]


async def _authenticate_connection(
    websocket: WebSocket,
    cookie_settings: Inject[AuthCookieSettings],
    token_issuer: Inject[TokenIssuer],
    env: Inject[EnvSettings],
) -> AuthenticatedConnection:
    # Browsers send cookies on cross-site handshakes and CORS does not cover
    # WebSockets, so the Origin allowlist is the guard against socket hijacking.
    if websocket.headers.get("origin") not in env.allowed_origins:
        raise ForbiddenOriginError
    payload = _get_access_token_payload(websocket, cookie_settings, token_issuer)
    return AuthenticatedConnection(
        user_id=payload.user_id, expires_at=payload.expires_at
    )


async def _connection_expiry(
    connection: Inject[AuthenticatedConnection],
) -> RpcConnectionExpiry:
    # Canon closes the socket with `credentials_expired` when the access cookie
    # expires; the client's next stream renews the cookie on a new socket.
    return RpcConnectionExpiry(connection.expires_at.timestamp())


AUTHENTICATED_WEBSOCKET = WebSocketPolicy(
    context=_connection_expiry,
    hooks=(_authenticate_connection,),
    rejects=(AUTHENTICATION_REQUIRED_ERROR, _FORBIDDEN_ORIGIN_ERROR),
)

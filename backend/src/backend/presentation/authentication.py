from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from dishka import Provider, Scope, from_context, provide
from fastapi import Depends, Request, WebSocket, status
from fastapi_canon import Error, Inject, RouterPolicy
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
class AuthenticatedUser:
    """The user behind a request's access cookie and when that cookie expires."""

    id: UUID
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class RefreshingUser:
    """The user whose refresh cookie asks for a new session."""

    id: UUID


def _authenticate(
    conn: HTTPConnection,
    cookie_settings: AuthCookieSettings,
    token_issuer: TokenIssuer,
) -> AuthenticatedUser:
    """Read the user from the access cookie of a request or socket handshake."""
    payload = _token_payload(
        conn,
        token_issuer,
        cookie_name=cookie_settings.access_token_name,
        expected_type=TokenType.ACCESS,
    )
    return AuthenticatedUser(id=payload.user_id, expires_at=payload.expires_at)


def _authenticate_refresh(
    conn: HTTPConnection,
    cookie_settings: AuthCookieSettings,
    token_issuer: TokenIssuer,
) -> RefreshingUser:
    """Read the user from the refresh cookie of a request."""
    payload = _token_payload(
        conn,
        token_issuer,
        cookie_name=cookie_settings.refresh_token_name,
        expected_type=TokenType.REFRESH,
    )
    return RefreshingUser(id=payload.user_id)


def _token_payload(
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


class AuthenticationProvider(Provider):
    """Provides the request's `AuthenticatedUser` and `RefreshingUser` from its cookies."""

    # Canon opens each HTTP request's scope with the request as context.
    request = from_context(provides=Request, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def authenticated_user(
        self,
        request: Request,
        cookie_settings: AuthCookieSettings,
        token_issuer: TokenIssuer,
    ) -> AuthenticatedUser:
        return _authenticate(request, cookie_settings, token_issuer)

    @provide(scope=Scope.REQUEST)
    def refreshing_user(
        self,
        request: Request,
        cookie_settings: AuthCookieSettings,
        token_issuer: TokenIssuer,
    ) -> RefreshingUser:
        return _authenticate_refresh(request, cookie_settings, token_issuer)


async def _require_user(_user: Inject[AuthenticatedUser]) -> None:
    """Resolve the user so a route without a user parameter still needs one."""


AUTHENTICATED = RouterPolicy(
    dependencies=(Depends(_require_user),),
    raises=(AUTHENTICATION_REQUIRED_ERROR,),
)
"""Router policy: every route needs a valid access cookie, else 401."""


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
    return _authenticate(websocket, cookie_settings, token_issuer)


async def _connection_expiry(
    user: Inject[AuthenticatedUser],
) -> RpcConnectionExpiry:
    # Canon closes the socket with `credentials_expired` when the access cookie
    # expires; the client's next stream renews the cookie on a new socket.
    return RpcConnectionExpiry(user.expires_at.timestamp())


AUTHENTICATED_WEBSOCKET = WebSocketPolicy(
    context=_connection_expiry,
    hooks=(_authenticate_connection,),
    rejects=(AUTHENTICATION_REQUIRED_ERROR, _FORBIDDEN_ORIGIN_ERROR),
)

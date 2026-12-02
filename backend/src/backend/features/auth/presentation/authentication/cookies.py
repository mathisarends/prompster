from dataclasses import dataclass
from uuid import UUID

from starlette.requests import HTTPConnection

from backend.features.auth.presentation.authentication.errors import (
    AuthenticationRequiredError,
)
from backend.shared.authentication import (
    AuthenticatedUser,
    SameSitePolicy,
    SessionExpiredError,
    SessionInvalidError,
    TokenIssuer,
    TokenPayload,
    TokenType,
)


@dataclass(frozen=True, slots=True)
class AuthCookieSettings:
    access_token_name: str
    refresh_token_name: str
    access_token_max_age_seconds: int
    refresh_token_max_age_seconds: int
    same_site_dev: SameSitePolicy
    same_site_prod: SameSitePolicy


@dataclass(frozen=True, slots=True)
class RefreshingUser:
    """The user whose refresh cookie asks for a new session."""

    id: UUID


def authenticate_access(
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


def authenticate_refresh(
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

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import WebSocket
from fastapi_canon import CookieAuth, Inject, authenticated, gate, ref

from backend.env import EnvSettings
from backend.features.auth.application import AuthenticationRequiredError
from backend.features.auth.presentation.cookies import AuthCookieSettings
from backend.features.auth.presentation.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
    FORBIDDEN_ORIGIN_ERROR,
)
from backend.shared.authentication import (
    AuthenticatedUser,
    SessionExpiredError,
    SessionInvalidError,
    TokenIssuer,
    TokenPayload,
    TokenType,
)

cookies = ref(AuthCookieSettings)


@dataclass(frozen=True, slots=True)
class RefreshingUser:
    id: UUID


@gate(denied=FORBIDDEN_ORIGIN_ERROR)
async def allowed_origin(websocket: WebSocket, env: Inject[EnvSettings]) -> bool:
    return websocket.headers.get("origin") in env.allowed_origins


@authenticated(
    denied=AUTHENTICATION_REQUIRED_ERROR,
    expires_at=lambda user: user.access_expires_at.timestamp(),
)
async def signed_in(
    token: Annotated[str, CookieAuth(cookies.access_token_name)],
    token_issuer: Inject[TokenIssuer],
) -> AuthenticatedUser:
    payload = _token_payload(
        token,
        token_issuer,
        expected_type=TokenType.ACCESS,
    )
    return AuthenticatedUser(id=payload.user_id, access_expires_at=payload.expires_at)


@authenticated(denied=AUTHENTICATION_REQUIRED_ERROR)
async def refreshing_session(
    token: Annotated[str, CookieAuth(cookies.refresh_token_name)],
    token_issuer: Inject[TokenIssuer],
) -> RefreshingUser:
    payload = _token_payload(
        token,
        token_issuer,
        expected_type=TokenType.REFRESH,
    )
    return RefreshingUser(id=payload.user_id)


def _token_payload(
    token: str,
    token_issuer: TokenIssuer,
    *,
    expected_type: TokenType,
) -> TokenPayload:
    try:
        return token_issuer.validate(token, expected_type=expected_type)
    except (SessionExpiredError, SessionInvalidError) as exc:
        raise AuthenticationRequiredError from exc

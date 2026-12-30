from collections.abc import Mapping
from datetime import UTC, datetime

from canon import Feature, authenticated, inject
from canon.integrations import http, ws

from backend.env import EnvSettings
from backend.presentation.authentication.cookies import (
    AuthCookieSettings,
    RefreshingUser,
    token_payload,
)
from backend.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
    FORBIDDEN_ORIGIN_ERROR,
    AuthenticationRequiredError,
    ForbiddenOriginError,
)
from backend.shared.authentication import (
    DEFAULT_ACCESS_COOKIE,
    DEFAULT_REFRESH_COOKIE,
    AuthenticatedUser,
    TokenIssuer,
    TokenType,
)


class CookieIdentity:
    def __init__(self, settings: AuthCookieSettings, issuer: TokenIssuer) -> None:
        self._settings = settings
        self._issuer = issuer

    def access(self, cookies: Mapping[str, str]) -> AuthenticatedUser:
        payload = token_payload(
            cookies,
            self._issuer,
            cookie_name=self._settings.access_token_name,
            expected_type=TokenType.ACCESS,
        )
        if payload.expires_at <= datetime.now(UTC):
            raise AuthenticationRequiredError
        return AuthenticatedUser(
            id=payload.user_id, access_expires_at=payload.expires_at
        )

    def refresh(self, cookies: Mapping[str, str]) -> RefreshingUser:
        payload = token_payload(
            cookies,
            self._issuer,
            cookie_name=self._settings.refresh_token_name,
            expected_type=TokenType.REFRESH,
        )
        return RefreshingUser(id=payload.user_id)


class Authentication(Feature):
    @authenticated(
        cookie=http.Cookie(TokenType.ACCESS, DEFAULT_ACCESS_COOKIE),
        raises=[AUTHENTICATION_REQUIRED_ERROR],
    )
    def signed_in(
        self, request: http.Request = inject(), identity: CookieIdentity = inject()
    ) -> AuthenticatedUser:
        return identity.access(request.cookies)

    @authenticated(
        cookie=http.Cookie(TokenType.REFRESH, DEFAULT_REFRESH_COOKIE),
        raises=[AUTHENTICATION_REQUIRED_ERROR],
    )
    def refreshing_session(
        self, request: http.Request = inject(), identity: CookieIdentity = inject()
    ) -> RefreshingUser:
        return identity.refresh(request.cookies)

    @authenticated(
        raises=[AUTHENTICATION_REQUIRED_ERROR, FORBIDDEN_ORIGIN_ERROR],
        expires_at=lambda user: user.access_expires_at,
    )
    def socket_user(
        self,
        connection: ws.Connection = inject(),
        env: EnvSettings = inject(),
        identity: CookieIdentity = inject(),
    ) -> AuthenticatedUser:
        if connection.headers.get("origin") not in env.allowed_origins:
            raise ForbiddenOriginError
        return identity.access(connection.cookies)

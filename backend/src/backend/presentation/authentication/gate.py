from contextvars import ContextVar
from datetime import UTC, datetime

from canon import Feature, authenticated, inject
from canon.integrations import http
from starlette.requests import HTTPConnection

from backend.presentation.authentication.cookies import (
    AuthCookieSettings,
    RefreshingUser,
    token_payload,
)
from backend.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
    FORBIDDEN_ORIGIN_ERROR,
    AuthenticationRequiredError,
)
from backend.shared.authentication import AuthenticatedUser, TokenIssuer, TokenType

socket_identity: ContextVar[AuthenticatedUser | None] = ContextVar(
    "socket_identity", default=None
)


class CookieIdentity:
    def __init__(self, settings: AuthCookieSettings, issuer: TokenIssuer) -> None:
        self._settings = settings
        self._issuer = issuer

    def access(self, conn: HTTPConnection) -> AuthenticatedUser:
        payload = token_payload(
            conn,
            self._issuer,
            cookie_name=self._settings.access_token_name,
            expected_type=TokenType.ACCESS,
        )
        if payload.expires_at <= datetime.now(UTC):
            raise AuthenticationRequiredError
        return AuthenticatedUser(
            id=payload.user_id, access_expires_at=payload.expires_at
        )

    def refresh(self, conn: HTTPConnection) -> RefreshingUser:
        payload = token_payload(
            conn,
            self._issuer,
            cookie_name=self._settings.refresh_token_name,
            expected_type=TokenType.REFRESH,
        )
        return RefreshingUser(id=payload.user_id)


class Authentication(Feature):
    @authenticated(raises=[AUTHENTICATION_REQUIRED_ERROR])
    def signed_in(
        self, request: http.Request = inject(), identity: CookieIdentity = inject()
    ) -> AuthenticatedUser:
        return identity.access(request)

    @authenticated(raises=[AUTHENTICATION_REQUIRED_ERROR])
    def refreshing_session(
        self, request: http.Request = inject(), identity: CookieIdentity = inject()
    ) -> RefreshingUser:
        return identity.refresh(request)

    @authenticated(
        raises=[AUTHENTICATION_REQUIRED_ERROR, FORBIDDEN_ORIGIN_ERROR],
        expires_at=lambda user: user.access_expires_at,
    )
    def socket_user(self) -> AuthenticatedUser:
        user = socket_identity.get()
        if user is None:
            raise AuthenticationRequiredError
        return user

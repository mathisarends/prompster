from dishka import Provider, Scope, from_context, provide
from fastapi import Depends, Request
from fastapi_canon import Inject, RouterPolicy

from backend.features.auth.presentation.authentication.cookies import (
    AuthCookieSettings,
    RefreshingUser,
    authenticate_access,
    authenticate_refresh,
)
from backend.features.auth.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
)
from backend.shared.authentication import AuthenticatedUser, TokenIssuer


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
        return authenticate_access(request, cookie_settings, token_issuer)

    @provide(scope=Scope.REQUEST)
    def refreshing_user(
        self,
        request: Request,
        cookie_settings: AuthCookieSettings,
        token_issuer: TokenIssuer,
    ) -> RefreshingUser:
        return authenticate_refresh(request, cookie_settings, token_issuer)


async def _require_user(_user: Inject[AuthenticatedUser]) -> None:
    """Resolve the user so a route without a user parameter still needs one."""


AUTHENTICATED = RouterPolicy(
    dependencies=(Depends(_require_user),),
    raises=(AUTHENTICATION_REQUIRED_ERROR,),
)
"""Router policy: every route needs a valid access cookie, else 401."""

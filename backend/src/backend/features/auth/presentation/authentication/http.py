from dishka import Provider, Scope, from_context, provide
from fastapi import Depends, Request
from fastapi_canon import Inject, RouterPolicy

from backend.features.auth.presentation.authentication.cookies import (
    AuthCookieSettings,
    RefreshingUser,
    authenticate_by_access_cookie,
    authenticate_by_refresh_cookie,
)
from backend.features.auth.presentation.authentication.errors import (
    AUTHENTICATION_REQUIRED_ERROR,
)
from backend.shared.authentication import AuthenticatedUser, TokenIssuer


class AuthenticationProvider(Provider):
    request = from_context(provides=Request, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def authenticated_user(
        self,
        request: Request,
        cookie_settings: AuthCookieSettings,
        token_issuer: TokenIssuer,
    ) -> AuthenticatedUser:
        return authenticate_by_access_cookie(request, cookie_settings, token_issuer)

    @provide(scope=Scope.REQUEST)
    def refreshing_user(
        self,
        request: Request,
        cookie_settings: AuthCookieSettings,
        token_issuer: TokenIssuer,
    ) -> RefreshingUser:
        return authenticate_by_refresh_cookie(request, cookie_settings, token_issuer)


async def _require_user(_user: Inject[AuthenticatedUser]) -> None:
    pass


AUTHENTICATED = RouterPolicy(
    dependencies=(Depends(_require_user),),
    raises=(AUTHENTICATION_REQUIRED_ERROR,),
)

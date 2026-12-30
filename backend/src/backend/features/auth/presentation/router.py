from typing import Annotated

from canon import Feature, contract, inject, public
from canon.integrations import http
from fastapi import Query, status
from fastapi.responses import HTMLResponse, RedirectResponse

from backend.env import EnvSettings
from backend.features.auth.application import (
    GoogleOAuthFlow,
    RefreshSession,
    SpotifyOAuthFlow,
)
from backend.features.auth.presentation.cookies import AuthCookies
from backend.features.auth.presentation.errors import INVALID_OAUTH_STATE_ERROR
from backend.features.auth.presentation.popup import OAuthPopupResponse
from backend.features.auth.presentation.state_cookies import (
    GoogleOAuthStateCookies,
    SpotifyLoginOAuthStateCookies,
)
from backend.presentation import api_v1
from backend.presentation.authentication import (
    SESSION_INVALID_ERROR,
    Authentication,
    RefreshingUser,
)

_auth = api_v1.prefix("/auth")
_google = _auth.prefix("/google")
_spotify = _auth.prefix("/spotify")


class Auth(Feature, requires=public):
    @_google.get("/login", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    @contract(raises=[INVALID_OAUTH_STATE_ERROR])
    async def google_login(
        self,
        google_auth_flow: GoogleOAuthFlow = inject(),
        google_oauth_state_cookies: GoogleOAuthStateCookies = inject(),
    ) -> RedirectResponse:
        authorization_request = google_auth_flow.login()

        redirect_response = RedirectResponse(
            url=authorization_request.authorization_url,
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        )
        google_oauth_state_cookies.set(
            response=redirect_response,
            state=authorization_request.state,
        )
        return redirect_response

    @_google.get("/callback", include_in_schema=False)
    async def google_callback(
        self,
        state: Annotated[str, Query(min_length=1, max_length=4096)],
        code: Annotated[str | None, Query(min_length=1, max_length=4096)] = None,
        error: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
        *,
        request: http.Request = inject(),
        google_auth_flow: GoogleOAuthFlow = inject(),
        auth_cookies: AuthCookies = inject(),
        google_oauth_state_cookies: GoogleOAuthStateCookies = inject(),
        env_config: EnvSettings = inject(),
    ) -> HTMLResponse:
        result = await google_auth_flow.callback(
            code=code,
            state=state,
            error=error,
            expected_oauth_state=google_oauth_state_cookies.read(request=request),
        )

        if result.succeeded and result.session is not None:
            response = OAuthPopupResponse.success(
                target_origin=env_config.frontend_base_url
            )
            auth_cookies.set(response, result.session)
        else:
            response = OAuthPopupResponse.error(
                target_origin=env_config.frontend_base_url,
                reason=result.error_reason or "invalid_credentials",
            )

        google_oauth_state_cookies.clear(response)
        return response

    @_spotify.get("/login", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    @contract(raises=[INVALID_OAUTH_STATE_ERROR])
    async def spotify_login(
        self,
        spotify_oauth_flow: SpotifyOAuthFlow = inject(),
        spotify_login_state_cookies: SpotifyLoginOAuthStateCookies = inject(),
    ) -> RedirectResponse:
        authorization_request = spotify_oauth_flow.login()

        redirect_response = RedirectResponse(
            url=authorization_request.authorization_url,
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        )
        spotify_login_state_cookies.set(
            response=redirect_response,
            state=authorization_request.state,
        )
        return redirect_response

    @_spotify.get("/callback", include_in_schema=False)
    async def spotify_login_callback(
        self,
        state: Annotated[str, Query(min_length=1, max_length=4096)],
        code: Annotated[str | None, Query(min_length=1, max_length=4096)] = None,
        error: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
        *,
        request: http.Request = inject(),
        spotify_oauth_flow: SpotifyOAuthFlow = inject(),
        auth_cookies: AuthCookies = inject(),
        spotify_login_state_cookies: SpotifyLoginOAuthStateCookies = inject(),
        env_config: EnvSettings = inject(),
    ) -> HTMLResponse:
        result = await spotify_oauth_flow.callback(
            code=code,
            state=state,
            error=error,
            expected_oauth_state=spotify_login_state_cookies.read(request=request),
        )

        if result.succeeded and result.session is not None:
            response = OAuthPopupResponse.for_spotify_login(
                target_origin=env_config.frontend_base_url,
                succeeded=True,
                reason=None,
            )
            auth_cookies.set(response, result.session)
        else:
            response = OAuthPopupResponse.for_spotify_login(
                target_origin=env_config.frontend_base_url,
                succeeded=False,
                reason=result.error_reason or "invalid_credentials",
            )

        spotify_login_state_cookies.clear(response)
        return response

    @_auth.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
    async def logout(
        self, response: http.Response = inject(), auth_cookies: AuthCookies = inject()
    ) -> None:
        auth_cookies.delete(response)

    @_auth.post("/refresh", status_code=status.HTTP_204_NO_CONTENT)
    @contract(
        requires=Authentication.refreshing_session, raises=[SESSION_INVALID_ERROR]
    )
    async def refresh(
        self,
        *,
        refreshing_user: RefreshingUser = inject(),
        response: http.Response = inject(),
        refresh_session: RefreshSession = inject(),
        auth_cookies: AuthCookies = inject(),
    ) -> None:
        new_session = await refresh_session(user_id=refreshing_user.id)

        auth_cookies.set(response, new_session)

from canon import Feature, contract, inject
from canon.integrations import http
from fastapi import status
from fastapi.responses import RedirectResponse

from backend.features.auth.presentation import INVALID_OAUTH_STATE_ERROR
from backend.features.oauth_connections.application import (
    GetSpotifyAccessToken,
    SpotifyOAuthConnectionService,
)
from backend.features.oauth_connections.presentation.errors import (
    SPOTIFY_CONNECTION_NOT_FOUND_ERROR,
    SPOTIFY_TOKEN_REVOKED_ERROR,
)
from backend.features.oauth_connections.presentation.schema import (
    SpotifyAccessTokenResponse,
)
from backend.features.oauth_connections.presentation.state_cookies import (
    SpotifyOAuthStateCookies,
)
from backend.presentation import api_v1
from backend.presentation.authentication import Authentication
from backend.shared.authentication import AuthenticatedUser

_spotify = api_v1.prefix("/auth/spotify")


class SpotifyAccount(Feature, name="spotify", requires=Authentication.signed_in):
    current_user = inject(AuthenticatedUser)

    @_spotify.get("/connect", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    @contract(raises=[INVALID_OAUTH_STATE_ERROR])
    async def connect(
        self,
        service: SpotifyOAuthConnectionService = inject(),
        spotify_oauth_state_cookies: SpotifyOAuthStateCookies = inject(),
    ) -> RedirectResponse:
        authorization_request = service.start_connect(user_id=self.current_user.id)
        response = RedirectResponse(
            url=authorization_request.authorization_url,
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        )
        spotify_oauth_state_cookies.set(
            response=response,
            state=authorization_request.state,
        )
        return response

    @_spotify.delete(status_code=status.HTTP_204_NO_CONTENT)
    async def disconnect(
        self, service: SpotifyOAuthConnectionService = inject()
    ) -> None:
        await service.disconnect(user_id=self.current_user.id)

    @_spotify.get("/token")
    @contract(raises=[SPOTIFY_CONNECTION_NOT_FOUND_ERROR, SPOTIFY_TOKEN_REVOKED_ERROR])
    async def get_access_token(
        self,
        response: http.Response = inject(),
        token_service: GetSpotifyAccessToken = inject(),
    ) -> SpotifyAccessTokenResponse:
        response.headers["Cache-Control"] = "no-store"

        access_token = await token_service(
            user_id=self.current_user.id,
        )

        return SpotifyAccessTokenResponse(
            access_token=access_token.access_token,
            expires_in=access_token.expires_in,
            scope=access_token.scope,
        )

from dishka import Provider, Scope, provide

from backend.env import EnvSettings
from backend.features.auth.application import SpotifyLoginProvider
from backend.features.auth.infrastructure import JwtSettings, OAuthStateSettings
from backend.features.oauth_connections.application import (
    GetSpotifyAccessToken,
    SpotifyAccountLoginProvider,
    SpotifyOAuthConnectionService,
    SpotifyOAuthProvider,
)
from backend.features.oauth_connections.domain import OAuthConnectionRepository
from backend.features.oauth_connections.infrastructure.cipher import (
    FernetOAuthTokenCipher,
    OAuthTokenCipher,
)
from backend.features.oauth_connections.infrastructure.client import (
    SpotifyOAuthClient,
)
from backend.features.oauth_connections.infrastructure.repository import (
    SqlOAuthConnectionRepository,
)
from backend.features.oauth_connections.infrastructure.settings import (
    SpotifyAuthSettings,
)
from backend.features.oauth_connections.presentation.state_cookies import (
    SpotifyOAuthStateCookies,
)


class OAuthConnectionsProvider(Provider):
    spotify_oauth_provider = provide(
        SpotifyOAuthClient, provides=SpotifyOAuthProvider, scope=Scope.APP
    )
    connection_repository = provide(
        SqlOAuthConnectionRepository,
        provides=OAuthConnectionRepository,
        scope=Scope.REQUEST,
    )
    oauth_connection_service = provide(
        SpotifyOAuthConnectionService, scope=Scope.REQUEST
    )
    spotify_login_provider = provide(
        SpotifyAccountLoginProvider, provides=SpotifyLoginProvider, scope=Scope.REQUEST
    )
    get_spotify_access_token = provide(GetSpotifyAccessToken, scope=Scope.REQUEST)

    @provide(scope=Scope.APP)
    def provide_spotify_auth_settings(
        self,
        env_config: EnvSettings,
    ) -> SpotifyAuthSettings:
        settings = SpotifyAuthSettings()
        settings.validate_redirect_host(env_config.frontend_base_url)
        return settings

    @provide(scope=Scope.APP)
    def provide_token_cipher(
        self,
        spotify_auth_settings: SpotifyAuthSettings,
    ) -> OAuthTokenCipher:
        return FernetOAuthTokenCipher(
            encryption_key=spotify_auth_settings.token_encryption_key.get_secret_value(),
        )

    @provide(scope=Scope.REQUEST)
    def provide_spotify_oauth_state_cookies(
        self,
        jwt_settings: JwtSettings,
        spotify_auth_settings: SpotifyAuthSettings,
        oauth_state_settings: OAuthStateSettings,
        *,
        env_config: EnvSettings,
    ) -> SpotifyOAuthStateCookies:
        return SpotifyOAuthStateCookies(
            cookie_name=spotify_auth_settings.state_cookie_name,
            ttl_seconds=oauth_state_settings.ttl_seconds,
            signing_secret=jwt_settings.jwt_secret.get_secret_value(),
            frontend_base_url=env_config.frontend_base_url,
            env_config=env_config,
        )

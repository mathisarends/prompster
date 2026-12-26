from typing import Final

from dishka import Provider, Scope, provide

from backend.env import EnvSettings
from backend.features.auth.application import (
    GoogleOAuthFlow,
    GoogleOAuthProvider,
    RefreshSession,
    SpotifyOAuthFlow,
)
from backend.features.auth.infrastructure.google import GoogleOAuthClient
from backend.features.auth.infrastructure.jwt import JwtTokenIssuer
from backend.features.auth.infrastructure.settings import (
    AuthSettings,
    GoogleAuthSettings,
    JwtSettings,
    OAuthStateSettings,
)
from backend.features.auth.presentation import (
    AuthCookies,
    AuthCookieSettings,
    GoogleOAuthStateCookies,
    SpotifyLoginOAuthStateCookies,
)
from backend.features.oauth_connections.infrastructure.settings import (
    SpotifyAuthSettings,
)
from backend.features.user.domain import UserRepository
from backend.features.user.infrastructure.repository import SqlUserRepository
from backend.shared.authentication import TokenIssuer

_SECONDS_PER_MINUTE: Final = 60
_SECONDS_PER_DAY: Final = 60 * 60 * 24


class AuthProvider(Provider):
    token_issuer = provide(JwtTokenIssuer, provides=TokenIssuer, scope=Scope.APP)
    google_oauth_provider = provide(
        GoogleOAuthClient, provides=GoogleOAuthProvider, scope=Scope.APP
    )
    user_repository = provide(
        SqlUserRepository, provides=UserRepository, scope=Scope.REQUEST
    )
    google_oauth_flow = provide(GoogleOAuthFlow, scope=Scope.REQUEST)
    spotify_oauth_flow = provide(SpotifyOAuthFlow, scope=Scope.REQUEST)
    refresh_session = provide(RefreshSession, scope=Scope.REQUEST)
    auth_cookies = provide(AuthCookies, scope=Scope.REQUEST)

    @provide(scope=Scope.APP)
    def provide_env_settings(self) -> EnvSettings:
        return EnvSettings()

    @provide(scope=Scope.APP)
    def provide_auth_settings(self) -> AuthSettings:
        return AuthSettings()

    @provide(scope=Scope.APP)
    def provide_jwt_settings(self) -> JwtSettings:
        return JwtSettings()

    @provide(scope=Scope.APP)
    def provide_auth_cookie_settings(
        self,
        auth_settings: AuthSettings,
        jwt_settings: JwtSettings,
    ) -> AuthCookieSettings:
        return AuthCookieSettings(
            access_token_name=auth_settings.access_token_cookie_name,
            refresh_token_name=auth_settings.jwt_refresh_token_cookie_name,
            access_token_max_age_seconds=(
                jwt_settings.jwt_access_token_expire_minutes * _SECONDS_PER_MINUTE
            ),
            refresh_token_max_age_seconds=(
                jwt_settings.jwt_refresh_token_expire_days * _SECONDS_PER_DAY
            ),
            same_site_dev=auth_settings.cookie_samesite_dev,
            same_site_prod=auth_settings.cookie_samesite_prod,
        )

    @provide(scope=Scope.APP)
    def provide_google_auth_settings(self) -> GoogleAuthSettings:
        return GoogleAuthSettings()

    @provide(scope=Scope.APP)
    def provide_oauth_state_settings(self) -> OAuthStateSettings:
        return OAuthStateSettings()

    @provide(scope=Scope.REQUEST)
    def provide_spotify_login_state_cookies(
        self,
        jwt_settings: JwtSettings,
        spotify_auth_settings: SpotifyAuthSettings,
        oauth_state_settings: OAuthStateSettings,
        *,
        env_config: EnvSettings,
    ) -> SpotifyLoginOAuthStateCookies:
        return SpotifyLoginOAuthStateCookies(
            cookie_name=spotify_auth_settings.login_state_cookie_name,
            ttl_seconds=oauth_state_settings.ttl_seconds,
            signing_secret=jwt_settings.jwt_secret.get_secret_value(),
            frontend_base_url=env_config.frontend_base_url,
            env_config=env_config,
        )

    @provide(scope=Scope.REQUEST)
    def provide_google_oauth_state_cookies(
        self,
        jwt_settings: JwtSettings,
        google_auth_settings: GoogleAuthSettings,
        oauth_state_settings: OAuthStateSettings,
        *,
        env_config: EnvSettings,
    ) -> GoogleOAuthStateCookies:
        return GoogleOAuthStateCookies(
            cookie_name=google_auth_settings.state_cookie_name,
            ttl_seconds=oauth_state_settings.ttl_seconds,
            signing_secret=jwt_settings.jwt_secret.get_secret_value(),
            frontend_base_url=env_config.frontend_base_url,
            env_config=env_config,
        )

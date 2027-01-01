from typing import Final

from dishka import Provider, Scope, provide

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
from backend.shared.authentication import (
    AuthCookieSettings,
    OAuthStatePolicy,
    TokenIssuer,
)

_SECONDS_PER_MINUTE: Final = 60
_SECONDS_PER_DAY: Final = 60 * 60 * 24


class AuthProvider(Provider):
    token_issuer = provide(JwtTokenIssuer, provides=TokenIssuer, scope=Scope.APP)
    google_oauth_provider = provide(
        GoogleOAuthClient, provides=GoogleOAuthProvider, scope=Scope.APP
    )
    google_oauth_flow = provide(GoogleOAuthFlow, scope=Scope.REQUEST)
    spotify_oauth_flow = provide(SpotifyOAuthFlow, scope=Scope.REQUEST)
    refresh_session = provide(RefreshSession, scope=Scope.REQUEST)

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

    @provide(scope=Scope.APP)
    def provide_oauth_state_policy(
        self, state_settings: OAuthStateSettings, jwt_settings: JwtSettings
    ) -> OAuthStatePolicy:
        return OAuthStatePolicy(
            ttl_seconds=state_settings.ttl_seconds,
            signing_secret=jwt_settings.jwt_secret,
        )

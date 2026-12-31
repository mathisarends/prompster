from dishka import Provider, Scope
from fastapi_canon import Feature

from backend.env import EnvSettings
from backend.features.auth.infrastructure import AuthSettings, GoogleAuthSettings
from backend.features.auth.infrastructure.provider import AuthProvider
from backend.features.auth.presentation import (
    AuthCookies,
    GoogleOAuthStateCookies,
    SpotifyLoginOAuthStateCookies,
    router,
)
from backend.shared.authentication import OAuthStatePolicy


def _google_state_cookies(
    settings: GoogleAuthSettings, policy: OAuthStatePolicy, env_config: EnvSettings
) -> GoogleOAuthStateCookies:
    return GoogleOAuthStateCookies(settings.state_cookie_name, policy, env_config)


def _spotify_login_state_cookies(
    settings: AuthSettings, policy: OAuthStatePolicy, env_config: EnvSettings
) -> SpotifyLoginOAuthStateCookies:
    return SpotifyLoginOAuthStateCookies(
        settings.spotify_login_state_cookie_name, policy, env_config
    )


cookies = Provider(scope=Scope.REQUEST)
cookies.provide(AuthCookies)
cookies.provide(_google_state_cookies)
cookies.provide(_spotify_login_state_cookies)

feature = Feature(
    name="auth",
    routers=[router],
    providers=[AuthProvider, cookies],
)

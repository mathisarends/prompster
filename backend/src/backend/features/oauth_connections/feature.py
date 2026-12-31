from dishka import Provider, Scope
from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.env import EnvSettings
from backend.features.oauth_connections.infrastructure import OAuthConnectionsProvider
from backend.features.oauth_connections.infrastructure.models import OAuthConnectionRow
from backend.features.oauth_connections.infrastructure.settings import (
    SpotifyAuthSettings,
)
from backend.features.oauth_connections.presentation import (
    SpotifyOAuthStateCookies,
    router,
)
from backend.shared.authentication import OAuthStatePolicy


def _state_cookies(
    settings: SpotifyAuthSettings, policy: OAuthStatePolicy, env_config: EnvSettings
) -> SpotifyOAuthStateCookies:
    return SpotifyOAuthStateCookies(settings.state_cookie_name, policy, env_config)


cookies = Provider(scope=Scope.REQUEST)
cookies.provide(_state_cookies)

feature = Feature(
    name="oauth_connections",
    routers=[router],
    providers=[OAuthConnectionsProvider, cookies],
    integrations=[Tables(OAuthConnectionRow)],
)

from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.features.oauth_connections.infrastructure import OAuthConnectionsProvider
from backend.features.oauth_connections.presentation import spotify_oauth_router
from backend.platform.database import OAuthConnectionModel

feature = Feature(
    name="oauth_connections",
    routers=[spotify_oauth_router],
    providers=[OAuthConnectionsProvider],
    integrations=[Tables(OAuthConnectionModel)],
)

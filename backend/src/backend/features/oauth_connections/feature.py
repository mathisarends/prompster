from fastapi_canon import Feature
from fastapi_canon.integrations.database import Tables

from backend.features.oauth_connections.infrastructure import OAuthConnectionsProvider
from backend.features.oauth_connections.infrastructure.models import OAuthConnectionRow
from backend.features.oauth_connections.presentation import router

feature = Feature(
    name="oauth_connections",
    routers=[router],
    providers=[OAuthConnectionsProvider],
    integrations=[Tables(OAuthConnectionRow)],
)

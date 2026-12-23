from fastapi_canon import Feature
from fastapi_canon.integrations import FeatureIntegrations

from backend.features.oauth_connections.infrastructure import OAuthConnectionsProvider
from backend.features.oauth_connections.infrastructure.orm import OAuthConnectionRow
from backend.features.oauth_connections.presentation import router

feature = Feature(
    name="oauth_connections",
    routers=[router],
    providers=[OAuthConnectionsProvider],
    integrations=FeatureIntegrations(tables=[OAuthConnectionRow]),
)

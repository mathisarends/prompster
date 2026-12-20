from fastapi_canon import Feature

from backend.features.spotify.infrastructure import SpotifyProvider
from backend.features.spotify.presentation import router

feature = Feature(
    name="spotify",
    routers=[router],
    providers=[SpotifyProvider],
)

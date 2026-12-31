from collections.abc import AsyncGenerator

from dishka import Provider, Scope, provide
from fastapi_canon.integrations.logging import register_secrets
from spotifyify import SpotifyClient, SpotifyCredentials
from spotifyify.cache_handler import MemoryCacheHandler

from backend.features.spotify.application import (
    SpotifyPlaylistCreator,
    SpotifySearch,
    SpotifySearchGateway,
)
from backend.features.spotify.infrastructure.cache import (
    SpotifySearchCache,
)
from backend.features.spotify.infrastructure.playlist import (
    SpotifyifyPlaylistCreator,
)
from backend.features.spotify.infrastructure.search import SpotifyifySearch


class SpotifyProvider(Provider):
    spotify_search_gateway = provide(
        SpotifyifySearch, provides=SpotifySearchGateway, scope=Scope.APP
    )
    spotify_search = provide(SpotifySearch, scope=Scope.APP)
    spotify_playlist_creator = provide(
        SpotifyifyPlaylistCreator, provides=SpotifyPlaylistCreator, scope=Scope.APP
    )

    @provide(scope=Scope.APP)
    def spotify_credentials(self) -> SpotifyCredentials:
        credentials = SpotifyCredentials()
        register_secrets(credentials)
        return credentials

    @provide(scope=Scope.APP)
    async def spotify(
        self,
        credentials: SpotifyCredentials,
    ) -> AsyncGenerator[SpotifyClient]:
        spotify = SpotifyClient(
            credentials=credentials,
            cache_handler=MemoryCacheHandler(),
        )
        try:
            yield spotify
        finally:
            await spotify.aclose()

    @provide(scope=Scope.APP)
    def provide_spotify_search_cache(self) -> SpotifySearchCache:
        return SpotifySearchCache()

from typing import Annotated

from canon import Feature, inject
from canon.integrations import http
from fastapi import Query

from backend.features.spotify.application import SpotifySearch
from backend.features.spotify.domain import SpotifySearchType
from backend.features.spotify.presentation.mapper import (
    to_spotify_unified_search_response,
)
from backend.features.spotify.presentation.schema import (
    SpotifyUnifiedSearchResponse,
)
from backend.presentation.authentication import Authentication
from backend.shared.authentication import AuthenticatedUser

_DEFAULT_SEARCH_TYPES = tuple(SpotifySearchType)


class Spotify(Feature, requires=Authentication.signed_in):
    current_user = inject(AuthenticatedUser)

    @http.get("/api/v1/spotify/search")
    async def search(
        self,
        query: Annotated[
            str, Query(min_length=1, max_length=200, description="Search query")
        ],
        types: Annotated[
            tuple[SpotifySearchType, ...], Query(description="Search resource types")
        ] = _DEFAULT_SEARCH_TYPES,
        limit: Annotated[int, Query(ge=1, le=50)] = 20,
        *,
        spotify_search: SpotifySearch = inject(),
    ) -> SpotifyUnifiedSearchResponse:
        search_results = await spotify_search.search(
            query=query,
            limit=limit,
            types=set(types),
            requester_id=str(self.current_user.id),
        )

        return to_spotify_unified_search_response(search_results)

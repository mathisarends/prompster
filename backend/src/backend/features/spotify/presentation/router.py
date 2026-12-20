from typing import Annotated

from fastapi import Query, status
from fastapi_canon import APIRouter, Inject

from backend.features.auth.presentation.authentication import AUTHENTICATED
from backend.features.spotify.application import SpotifySearch
from backend.features.spotify.domain import SpotifySearchType
from backend.features.spotify.presentation.mapper import (
    to_spotify_unified_search_response,
)
from backend.features.spotify.presentation.schema import (
    SpotifyUnifiedSearchResponse,
)
from backend.shared.authentication import AuthenticatedUser

spotify_router = APIRouter(
    prefix="/spotify",
    tags=["spotify"],
    requires=AUTHENTICATED,
)
_DEFAULT_SEARCH_TYPES = (
    SpotifySearchType.TRACK,
    SpotifySearchType.PLAYLIST,
    SpotifySearchType.ARTIST,
)


@spotify_router.get(
    "/search",
    response_model=SpotifyUnifiedSearchResponse,
    status_code=status.HTTP_200_OK,
    operation_id="search_spotify",
)
async def search_spotify(
    current_user: Inject[AuthenticatedUser],
    spotify_search: Inject[SpotifySearch],
    query: Annotated[
        str, Query(min_length=1, max_length=200, description="Search query")
    ],
    types: Annotated[
        set[SpotifySearchType],
        Query(description="Search resource types"),
    ] = _DEFAULT_SEARCH_TYPES,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> SpotifyUnifiedSearchResponse:
    search_results = await spotify_search.search(
        query=query,
        limit=limit,
        types=types,
        requester_id=str(current_user.id),
    )

    return to_spotify_unified_search_response(search_results)

from datetime import UTC, datetime

import httpx2
from spotifyify import RetryEvent
from spotifyify.http.retry_policy import HttpMethod

from backend.features.spotify.application import SpotifySearchGateway
from backend.features.spotify.domain import SearchResult, SpotifySearchType, Track


class FakeAppTokenProvider:
    async def get_access_token(
        self,
        require_user: bool,  # noqa: FBT001 -- signature of AccessTokenProvider
        scope: str | list[str] | tuple[str, ...] | None = None,
    ) -> str:
        return "app-token"


def make_retry_event(
    *, method: HttpMethod, path: str = "/playlists/playlist-1"
) -> RetryEvent:
    return RetryEvent(
        method=method,
        path=path,
        response=httpx2.Response(429),
        retry_number=1,
        max_retries=3,
        retry_in_seconds=2.0,
        retry_at=datetime(2024, 1, 1, tzinfo=UTC),
    )


class FakeSpotifyTrackLookup(SpotifySearchGateway):
    def __init__(self, track: Track | None) -> None:
        self.track = track
        self.received_track_id: str | None = None

    async def search(
        self,
        *,
        query: str,
        limit: int = 20,
        types: set[SpotifySearchType] | None = None,
        requester_id: str | None = None,
    ) -> SearchResult:
        raise NotImplementedError

    async def get_track_by_id(self, *, track_id: str) -> Track | None:
        self.received_track_id = track_id
        return self.track

from datetime import UTC, datetime

import httpx2
from spotifyify import RetryEvent
from spotifyify.http.retry_policy import HttpMethod


class FakeAppTokenProvider:
    async def get_access_token(
        self,
        require_user: bool,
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

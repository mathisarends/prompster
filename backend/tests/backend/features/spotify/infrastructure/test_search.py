import asyncio
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import contextmanager
from types import SimpleNamespace
from typing import Any, cast

import httpx2
from doubles.spotify import FakeAppTokenProvider, make_retry_event
from spotifyify import RetryEvent, SpotifyClient
from spotifyify.http.retry_policy import HttpMethod
from structlog.testing import capture_logs

from backend.features.spotify.domain import SpotifySearchType, Track
from backend.features.spotify.infrastructure.cache import (
    SpotifySearchCache,
)
from backend.features.spotify.infrastructure.search import SpotifyifySearch


def _make_search(spotify: Any) -> SpotifyifySearch:
    return SpotifyifySearch(
        spotify=spotify,
        search_cache=SpotifySearchCache(debounce_seconds=0.0),
    )


class _SearchStub:
    def __init__(
        self, items: list[SimpleNamespace], *, on_request: Callable[[], None]
    ) -> None:
        self._items = items
        self._on_request = on_request
        self.received_query: str | None = None
        self.received_limit: int | None = None
        self.call_count = 0

    async def iter_search(
        self, query: str, *, limit: int
    ) -> AsyncIterator[SimpleNamespace]:
        self.call_count += 1
        self.received_query = query
        self.received_limit = limit
        self._on_request()
        for item in self._items:
            yield item


class _SpotifyStub:
    def __init__(
        self,
        *,
        track_items: list[SimpleNamespace] | None = None,
        playlist_items: list[SimpleNamespace] | None = None,
        artist_items: list[SimpleNamespace] | None = None,
        retry: RetryEvent | None = None,
    ) -> None:
        self._retry = retry
        self.tracks = _SearchStub(items=track_items or [], on_request=self._emit_retry)
        self.playlists = _SearchStub(
            items=playlist_items or [], on_request=self._emit_retry
        )
        self.artists = _SearchStub(
            items=artist_items or [], on_request=self._emit_retry
        )
        self.retry_hook_callback: Callable[[RetryEvent], None] | None = None

    @contextmanager
    def retry_hook(self, hook: Callable[[RetryEvent], None]) -> Iterator[None]:
        self.retry_hook_callback = hook
        yield
        self.retry_hook_callback = None

    def _emit_retry(self) -> None:
        if self._retry is None:
            return
        assert self.retry_hook_callback is not None
        self.retry_hook_callback(self._retry)


def _track_payload(index: int) -> dict[str, Any]:
    return {
        "id": f"track{index}",
        "name": f"Track {index}",
        "type": "track",
        "uri": f"spotify:track:track{index}",
        "artists": [{"name": "Muse"}],
        "album": {
            "album_type": "album",
            "total_tracks": 1,
            "external_urls": {},
            "href": "https://api.spotify.com/v1/albums/album1",
            "id": "album1",
            "images": [],
            "name": "Origin",
            "release_date": "2001-06-18",
            "release_date_precision": "day",
            "type": "album",
            "uri": "spotify:album:album1",
            "artists": [],
        },
    }


def _paged_track_search(
    total: int,
    requested_limits: list[int],
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handle(request: httpx2.Request) -> httpx2.Response:
        limit = int(request.url.params["limit"])
        offset = int(request.url.params["offset"])
        requested_limits.append(limit)
        end = offset + limit
        next_url = (
            f"https://api.spotify.com/v1/search?offset={end}&limit={limit}"
            if end < total
            else None
        )
        return httpx2.Response(
            200,
            json={
                "tracks": {
                    "href": "https://api.spotify.com/v1/search",
                    "limit": limit,
                    "offset": offset,
                    "total": total,
                    "next": next_url,
                    "previous": None,
                    "items": [
                        _track_payload(index)
                        for index in range(offset, min(end, total))
                    ],
                }
            },
        )

    return handle


def _make_track() -> SimpleNamespace:
    return SimpleNamespace(
        id="1",
        name="Starlight",
        artists=[SimpleNamespace(name="Muse")],
        album=SimpleNamespace(
            name="Black Holes and Revelations",
            release_date="2006-01-01",
            images=[SimpleNamespace(url="https://example.com/cover.jpg")],
        ),
        external_urls=SimpleNamespace(
            spotify="https://open.spotify.com/track/1",
        ),
    )


def _make_artist() -> SimpleNamespace:
    return SimpleNamespace(
        id="artist-1",
        name="Muse",
        genres=["alternative rock", "rock"],
        followers=SimpleNamespace(total=1234567),
        popularity=91,
        images=[SimpleNamespace(url="https://example.com/muse.jpg")],
    )


def _make_playlist() -> SimpleNamespace:
    return SimpleNamespace(
        id="playlist-1",
        name="Muse Essentials",
        items=SimpleNamespace(total=42),
        images=[SimpleNamespace(url="https://example.com/playlist.jpg")],
        owner=SimpleNamespace(display_name="Spotify"),
    )


class TestSpotifyifySearch:
    def test_search_tracks_uses_default_limit(self) -> None:
        spotify = _SpotifyStub(track_items=[_make_track()])
        service = _make_search(cast(Any, spotify))

        result = asyncio.run(
            service.search(query="muse", types={SpotifySearchType.TRACK})
        )

        assert len(result.tracks) == 1
        assert result.tracks[0].title == "Starlight"
        assert result.tracks[0].artist == "Muse"
        assert spotify.tracks.received_query == "muse"
        assert spotify.tracks.received_limit == 10

    def test_search_tracks_uses_explicit_limit(self) -> None:
        spotify = _SpotifyStub(track_items=[_make_track()])
        service = _make_search(cast(Any, spotify))

        result = asyncio.run(
            service.search(query="muse", limit=7, types={SpotifySearchType.TRACK})
        )

        assert len(result.tracks) == 1
        assert spotify.tracks.received_query == "muse"
        assert spotify.tracks.received_limit == 7

    def test_search_artists_uses_default_limit(self) -> None:
        spotify = _SpotifyStub(artist_items=[_make_artist()])
        service = _make_search(cast(Any, spotify))

        result = asyncio.run(
            service.search(query="muse", types={SpotifySearchType.ARTIST})
        )

        assert len(result.artists) == 1
        assert result.artists[0].name == "Muse"
        assert result.artists[0].genres == ("alternative rock", "rock")
        assert result.artists[0].followers == 1234567
        assert result.artists[0].popularity == 91
        assert result.artists[0].image_url == "https://example.com/muse.jpg"
        assert spotify.artists.received_query == "muse"
        assert spotify.artists.received_limit == 10

    def test_search_unified_only_calls_requested_types(self) -> None:
        spotify = _SpotifyStub(
            track_items=[_make_track()],
            playlist_items=[_make_playlist()],
            artist_items=[_make_artist()],
        )
        service = _make_search(cast(Any, spotify))

        result = asyncio.run(
            service.search(
                query="muse",
                limit=5,
                types={SpotifySearchType.ARTIST},
            )
        )

        assert result.tracks == ()
        assert result.playlists == ()
        assert len(result.artists) == 1
        assert result.artists[0].name == "Muse"
        assert spotify.tracks.received_query is None
        assert spotify.playlists.received_query is None
        assert spotify.artists.received_query == "muse"
        assert spotify.artists.received_limit == 5

    def test_search_unified_returns_all_requested_types(self) -> None:
        spotify = _SpotifyStub(
            track_items=[_make_track()],
            playlist_items=[_make_playlist()],
            artist_items=[_make_artist()],
        )
        service = _make_search(cast(Any, spotify))

        result = asyncio.run(service.search(query="muse"))

        assert len(result.tracks) == 1
        assert len(result.playlists) == 1
        assert len(result.artists) == 1
        assert spotify.tracks.received_query == "muse"
        assert spotify.playlists.received_query == "muse"
        assert spotify.artists.received_query == "muse"

    def test_search_unified_short_circuits_blank_query(self) -> None:
        spotify = _SpotifyStub(
            track_items=[_make_track()],
            playlist_items=[_make_playlist()],
            artist_items=[_make_artist()],
        )
        service = _make_search(cast(Any, spotify))

        result = asyncio.run(service.search(query="  "))

        assert result.tracks == ()
        assert result.playlists == ()
        assert result.artists == ()
        assert spotify.tracks.received_query is None
        assert spotify.playlists.received_query is None
        assert spotify.artists.received_query is None

    def test_search_unified_debounces_superseded_requests(self) -> None:
        spotify = _SpotifyStub(track_items=[_make_track()])
        service = _make_search(cast(Any, spotify))

        async def _run() -> tuple[Any, Any]:
            first = asyncio.create_task(
                service.search(
                    query="sk",
                    limit=8,
                    types={SpotifySearchType.TRACK},
                    requester_id="user-1",
                )
            )
            second = asyncio.create_task(
                service.search(
                    query="ski",
                    limit=8,
                    types={SpotifySearchType.TRACK},
                    requester_id="user-1",
                )
            )
            return await asyncio.gather(first, second)

        first_result, second_result = asyncio.run(_run())

        assert first_result.tracks == ()
        assert first_result.playlists == ()
        assert first_result.artists == ()
        assert len(second_result.tracks) == 1
        assert spotify.tracks.call_count == 1
        assert spotify.tracks.received_query == "ski"

    def test_search_unified_coalesces_identical_inflight_requests(self) -> None:
        spotify = _SpotifyStub(track_items=[_make_track()])
        service = _make_search(cast(Any, spotify))

        async def _run() -> tuple[Any, Any]:
            first = asyncio.create_task(
                service.search(
                    query="muse",
                    limit=8,
                    types={SpotifySearchType.TRACK},
                    requester_id="user-1",
                )
            )
            second = asyncio.create_task(
                service.search(
                    query="muse",
                    limit=8,
                    types={SpotifySearchType.TRACK},
                    requester_id="user-1",
                )
            )
            return await asyncio.gather(first, second)

        first_result, second_result = asyncio.run(_run())

        assert len(first_result.tracks) == 1
        assert len(second_result.tracks) == 1
        assert spotify.tracks.call_count == 1

    def test_search_logs_client_retries(self) -> None:
        spotify = _SpotifyStub(
            track_items=[_make_track()],
            retry=make_retry_event(method=HttpMethod.GET, path="/search"),
        )
        service = _make_search(cast(Any, spotify))

        with capture_logs() as logs:
            result = asyncio.run(
                service.search(query="muse", types={SpotifySearchType.TRACK})
            )

        assert len(result.tracks) == 1
        assert spotify.retry_hook_callback is None
        assert logs == [
            {
                "event": "spotify.request_retried",
                "log_level": "warning",
                "method": "GET",
                "path": "/search",
                "status_code": 429,
                "retry_in_seconds": 2.0,
                "retry": 1,
                "max_retries": 3,
            }
        ]


class TestSpotifyClientContract:
    def test_search_pages_within_development_mode_limit(self) -> None:
        requested_limits: list[int] = []
        transport = httpx2.MockTransport(_paged_track_search(40, requested_limits))

        async def _run() -> tuple[Track, ...]:
            async with SpotifyClient(
                token_provider=FakeAppTokenProvider(),
                transport=transport,
            ) as spotify:
                result = await _make_search(spotify).search(
                    query="muse",
                    limit=25,
                    types={SpotifySearchType.TRACK},
                )
                return result.tracks

        tracks = asyncio.run(_run())

        assert [track.id for track in tracks] == [
            f"track{index}" for index in range(25)
        ]
        assert tracks[0].year == 2001
        assert requested_limits == [10, 10, 10]

    def test_get_track_returns_none_for_malformed_id_without_request(self) -> None:
        requests: list[httpx2.Request] = []

        def handle(request: httpx2.Request) -> httpx2.Response:
            requests.append(request)
            return httpx2.Response(200, json=_track_payload(1))

        async def _run() -> Track | None:
            async with SpotifyClient(
                token_provider=FakeAppTokenProvider(),
                transport=httpx2.MockTransport(handle),
            ) as spotify:
                return await _make_search(spotify).get_track_by_id(
                    track_id="bad id",
                )

        assert asyncio.run(_run()) is None
        assert requests == []

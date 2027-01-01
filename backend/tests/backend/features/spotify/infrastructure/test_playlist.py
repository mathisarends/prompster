import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any, cast

import httpx2
from doubles.spotify import FakeAppTokenProvider, make_retry_event
from spotifyify import SpotifyClient
from spotifyify.http.retry_policy import HttpMethod

from backend.features.spotify.application import (
    SpotifyRetry,
    forward_retries_to,
)
from backend.features.spotify.infrastructure.playlist import (
    SpotifyifyPlaylistCreator,
)


def _make_playlist_creator(spotify: Any | None = None) -> SpotifyifyPlaylistCreator:
    return SpotifyifyPlaylistCreator(spotify=spotify or _PlaylistCreatorSpotifyStub())


class _PlaylistCreatorPlaylistsStub:
    def __init__(self, spotify: _PlaylistCreatorSpotifyStub) -> None:
        self._spotify = spotify
        self.created_playlist_id = "playlist-1"
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    async def create(
        self,
        name: str,
        *,
        public: bool = False,
        collaborative: bool = False,
        description: str = "",
        user_id: str | None = None,
    ) -> SimpleNamespace:
        self.calls.append(
            (
                "create",
                (name,),
                {
                    "public": public,
                    "collaborative": collaborative,
                    "description": description,
                    "user_id": user_id,
                },
            )
        )
        self._emit_retry()
        return SimpleNamespace(id=self.created_playlist_id)

    async def update(
        self,
        playlist_id: str,
        *,
        name: str | None = None,
        public: bool | None = None,
        collaborative: bool | None = None,
        description: str | None = None,
    ) -> None:
        self.calls.append(
            (
                "update",
                (playlist_id,),
                {
                    "name": name,
                    "public": public,
                    "collaborative": collaborative,
                    "description": description,
                },
            )
        )
        self._emit_retry()

    async def replace(self, playlist_id: str, uris: list[str]) -> str | None:
        self.calls.append(("replace", (playlist_id, list(uris)), {}))
        self._emit_retry()
        return "snapshot-1"

    def _emit_retry(self) -> None:
        if self._spotify.retry_hook_callback is None:
            return
        self._spotify.retry_hook_callback(make_retry_event(method=HttpMethod.PUT))


class _PlaylistCreatorSpotifyStub:
    def __init__(self) -> None:
        self.playlists = _PlaylistCreatorPlaylistsStub(self)
        self.session_calls: list[tuple[str | None, Any]] = []
        self.retry_hook_callback = None

    @asynccontextmanager
    async def request_context(
        self,
        *,
        access_token: str | None = None,
        on_retry=None,
    ):
        self.session_calls.append((access_token, on_retry))
        self.retry_hook_callback = on_retry
        try:
            yield
        finally:
            self.retry_hook_callback = None


class TestSpotifyifyPlaylistCreator:
    def test_create_private_playlist_uses_user_token_flow(self) -> None:
        spotify = _PlaylistCreatorSpotifyStub()
        service = _make_playlist_creator(cast(Any, spotify))

        playlist_id = asyncio.run(
            service.create_private_playlist(
                access_token="token-123",
                name="Roadtrip",
                description="Late night drive",
            )
        )

        assert playlist_id == "playlist-1"
        assert spotify.playlists.calls == [
            (
                "create",
                ("Roadtrip",),
                {
                    "public": False,
                    "collaborative": False,
                    "description": "Late night drive",
                    "user_id": None,
                },
            ),
        ]
        assert len(spotify.session_calls) == 1
        assert spotify.session_calls[0][0] == "token-123"
        assert callable(spotify.session_calls[0][1])

    def test_update_playlist_and_replace_tracks_use_user_token(self) -> None:
        spotify = _PlaylistCreatorSpotifyStub()
        service = _make_playlist_creator(cast(Any, spotify))

        asyncio.run(
            service.update_playlist_details(
                access_token="token-123",
                playlist_id="playlist-1",
                name="Updated",
                description="Updated description",
            )
        )
        asyncio.run(
            service.replace_playlist_tracks(
                access_token="token-123",
                playlist_id="playlist-1",
                track_uris=["spotify:track:1", "spotify:track:2"],
            )
        )

        assert spotify.playlists.calls == [
            (
                "update",
                ("playlist-1",),
                {
                    "name": "Updated",
                    "public": None,
                    "collaborative": None,
                    "description": "Updated description",
                },
            ),
            (
                "replace",
                ("playlist-1", ["spotify:track:1", "spotify:track:2"]),
                {},
            ),
        ]
        assert [session_call[0] for session_call in spotify.session_calls] == [
            "token-123",
            "token-123",
        ]
        assert all(callable(session_call[1]) for session_call in spotify.session_calls)

    def test_reports_client_retries_to_the_active_queue(self) -> None:
        service = _make_playlist_creator()
        retries: asyncio.Queue[SpotifyRetry] = asyncio.Queue()

        with forward_retries_to(retries):
            asyncio.run(
                service.replace_playlist_tracks(
                    access_token="token-123",
                    playlist_id="playlist-1",
                    track_uris=["spotify:track:1"],
                )
            )

        assert retries.get_nowait() == SpotifyRetry(
            attempt=1, max_attempts=3, retry_in_seconds=2.0
        )
        assert retries.empty()


class TestSpotifyClientContract:
    def test_playlist_export_uses_user_token_on_current_routes(self) -> None:
        requests: list[tuple[str, str, str | None]] = []

        def handle(request: httpx2.Request) -> httpx2.Response:
            requests.append(
                (
                    request.method,
                    request.url.path,
                    request.headers.get("Authorization"),
                )
            )
            if request.method == "POST":
                return httpx2.Response(
                    201,
                    json={"id": "playlist1", "type": "playlist", "name": "Roadtrip"},
                )
            return httpx2.Response(200, json={"snapshot_id": "snapshot1"})

        async def _run() -> str:
            async with SpotifyClient(
                token_provider=FakeAppTokenProvider(),
                transport=httpx2.MockTransport(handle),
            ) as spotify:
                creator = SpotifyifyPlaylistCreator(spotify=spotify)
                playlist_id = await creator.create_private_playlist(
                    access_token="user-token",
                    name="Roadtrip",
                    description="Late night drive",
                )
                await creator.replace_playlist_tracks(
                    access_token="user-token",
                    playlist_id=playlist_id,
                    track_uris=["spotify:track:track1"],
                )
                return playlist_id

        assert asyncio.run(_run()) == "playlist1"
        assert requests == [
            ("POST", "/v1/me/playlists", "Bearer user-token"),
            ("PUT", "/v1/playlists/playlist1/items", "Bearer user-token"),
        ]

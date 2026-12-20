import asyncio

import pytest
from doubles.spotify import FakeSpotifyTrackLookup

from backend.features.spotify.application import SpotifySearch
from backend.features.spotify.domain import (
    InvalidTrackUriError,
    Track,
    TrackNotFoundError,
    TrackYearMissingError,
)


class TestSpotifyTrackLookup:
    @pytest.mark.parametrize(
        "spotify_uri",
        [
            "spotify:track:track-id",
            "https://open.spotify.com/track/track-id?si=abc",
            "track-id",
        ],
    )
    def test_get_track_resolves_uri_and_returns_complete_track(
        self,
        spotify_uri: str,
    ) -> None:
        track = Track(
            id="track-id",
            title="Starlight",
            artist="Muse",
            year=2006,
        )
        gateway = FakeSpotifyTrackLookup(track)
        search = SpotifySearch(gateway=gateway)

        result = asyncio.run(search.get_track(spotify_uri=spotify_uri))

        assert result == track
        assert gateway.received_track_id == "track-id"

    @pytest.mark.parametrize("spotify_uri", ["", "spotify:album:album-id"])
    def test_get_track_rejects_invalid_uri(self, spotify_uri: str) -> None:
        gateway = FakeSpotifyTrackLookup(None)
        search = SpotifySearch(gateway=gateway)

        with pytest.raises(InvalidTrackUriError):
            asyncio.run(search.get_track(spotify_uri=spotify_uri))

        assert gateway.received_track_id is None

    def test_get_track_raises_when_track_does_not_exist(self) -> None:
        gateway = FakeSpotifyTrackLookup(None)
        search = SpotifySearch(gateway=gateway)

        with pytest.raises(TrackNotFoundError):
            asyncio.run(search.get_track(spotify_uri="spotify:track:missing"))

        assert gateway.received_track_id == "missing"

    def test_get_track_raises_when_release_year_is_missing(self) -> None:
        gateway = FakeSpotifyTrackLookup(
            Track(
                id="track-id",
                title="Starlight",
                artist="Muse",
                year=None,
            )
        )
        search = SpotifySearch(gateway=gateway)

        with pytest.raises(TrackYearMissingError):
            asyncio.run(search.get_track(spotify_uri="spotify:track:track-id"))

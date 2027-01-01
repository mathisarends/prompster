import asyncio
from uuid import UUID

import pytest
from doubles.sessions import (
    FakeMessageAttachmentStore,
    FakeSessionRepository,
    FakeSessionSummaryQuery,
)
from doubles.spotify import FakeSpotifyTrackLookup

from backend.features.session.application import AddSpotifyTrack, Sessions
from backend.features.session.domain import Session
from backend.features.spotify.application import SpotifySearch
from backend.features.spotify.domain import Track, TrackYearMissingError


def test_adds_the_resolved_spotify_track_to_the_session() -> None:
    owner = UUID(int=1)
    session = Session.create(owner_id=owner)
    repository = FakeSessionRepository(session)
    lookup = FakeSpotifyTrackLookup(
        Track(
            id="track-id",
            title="Starlight",
            artist="Muse",
            year=2006,
            cover_url="https://example.com/cover.jpg",
        )
    )
    sessions = Sessions(
        repository, FakeSessionSummaryQuery([]), FakeMessageAttachmentStore()
    )
    add_track = AddSpotifyTrack(sessions, SpotifySearch(lookup))

    track = asyncio.run(
        add_track(
            session_id=session.id,
            user_id=owner,
            spotify_uri="https://open.spotify.com/track/track-id?si=test",
        )
    )

    assert lookup.received_track_id == "track-id"
    assert repository.saved_sessions == [session]
    assert session.playlist is not None
    assert session.playlist.tracks == [track]
    assert track.spotify_uri == "spotify:track:track-id"
    assert (track.title, track.artist, track.year) == ("Starlight", "Muse", 2006)
    assert track.cover_url == "https://example.com/cover.jpg"


def test_rejects_a_track_without_a_year_before_saving() -> None:
    owner = UUID(int=2)
    session = Session.create(owner_id=owner)
    repository = FakeSessionRepository(session)
    lookup = FakeSpotifyTrackLookup(
        Track(id="track-id", title="Starlight", artist="Muse")
    )
    sessions = Sessions(
        repository, FakeSessionSummaryQuery([]), FakeMessageAttachmentStore()
    )
    add_track = AddSpotifyTrack(sessions, SpotifySearch(lookup))

    with pytest.raises(TrackYearMissingError):
        asyncio.run(
            add_track(
                session_id=session.id,
                user_id=owner,
                spotify_uri="spotify:track:track-id",
            )
        )

    assert repository.saved_sessions == []
    assert session.playlist is None

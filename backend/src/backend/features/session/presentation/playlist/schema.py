from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from backend.presentation import Schema


class PlaylistTrackResponse(Schema):
    id: UUID
    title: str
    artist: str
    year: int
    spotify_uri: str | None = None
    cover_url: str | None = None


class PlaylistResponse(Schema):
    id: UUID
    name: str | None = None
    tracks: list[PlaylistTrackResponse]


class UserCurationEventTypeResponse(StrEnum):
    TRACK_ADDED = "track_added"
    TRACK_REMOVED = "track_removed"


class UserCurationEventResponse(Schema):
    id: UUID
    event_type: UserCurationEventTypeResponse
    track_id: UUID
    track_title: str
    track_artist: str
    track_year: int | None = Field(default=None, ge=1900, le=2100)
    track_spotify_uri: str | None = None
    track_cover_url: str | None = None
    occurred_at: datetime


class AddPlaylistTrackRequest(Schema):
    title: str = Field(min_length=1, max_length=300)
    artist: str = Field(min_length=1, max_length=300)
    year: int = Field(ge=1900, le=2100)
    spotify_uri: str | None = None
    cover_url: str | None = None


class AddSpotifyPlaylistTrackRequest(Schema):
    spotify_uri: str = Field(min_length=1, max_length=300)


class SpotifyPlaylistExportResponse(Schema):
    id: str
    name: str
    description: str
    url: str
    track_count: int

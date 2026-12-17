from dataclasses import dataclass
from enum import StrEnum

from harnessed import event
from harnessed.events import TransientEvent


class ResearchEventKind(StrEnum):
    TRACKS_FOUND = "research.tracks.found"
    PLAYLISTS_FOUND = "research.playlists.found"
    SPOTIFY_RETRY = "research.spotify.retry"


@dataclass(frozen=True, slots=True)
class FoundTrack:
    uri: str
    title: str
    artist: str
    year: int | None = None
    cover_url: str | None = None


@dataclass(frozen=True, slots=True)
class FoundPlaylist:
    id: str
    name: str
    cover_url: str | None = None


@event(ResearchEventKind.TRACKS_FOUND)
class TracksFoundEvent(TransientEvent):
    call_id: str
    tracks: tuple[FoundTrack, ...]


@event(ResearchEventKind.PLAYLISTS_FOUND)
class PlaylistsFoundEvent(TransientEvent):
    call_id: str
    playlists: tuple[FoundPlaylist, ...]


@event(ResearchEventKind.SPOTIFY_RETRY)
class SpotifyRetryEvent(TransientEvent):
    call_id: str
    tool_name: str
    attempt: int
    max_attempts: int
    retry_in_seconds: float | None = None
    status_code: int | None = None


RESEARCH_EVENTS = (TracksFoundEvent, PlaylistsFoundEvent, SpotifyRetryEvent)

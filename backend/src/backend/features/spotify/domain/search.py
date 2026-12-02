from dataclasses import dataclass
from enum import StrEnum

from backend.features.spotify.domain.catalog import Artist, Playlist, Track


class SearchType(StrEnum):
    TRACK = "track"
    PLAYLIST = "playlist"
    ARTIST = "artist"


DEFAULT_SEARCH_TYPES = frozenset(
    {
        SearchType.TRACK,
        SearchType.PLAYLIST,
        SearchType.ARTIST,
    }
)


@dataclass(frozen=True, slots=True)
class SearchResult:
    tracks: tuple[Track, ...]
    playlists: tuple[Playlist, ...]
    artists: tuple[Artist, ...]

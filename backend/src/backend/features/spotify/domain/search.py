from dataclasses import dataclass
from enum import StrEnum

from backend.features.spotify.domain.catalog import Artist, Playlist, Track


class SpotifySearchType(StrEnum):
    TRACK = "track"
    PLAYLIST = "playlist"
    ARTIST = "artist"


DEFAULT_SEARCH_TYPES = frozenset(
    {
        SpotifySearchType.TRACK,
        SpotifySearchType.PLAYLIST,
        SpotifySearchType.ARTIST,
    }
)


@dataclass(frozen=True, slots=True)
class SearchResult:
    tracks: tuple[Track, ...]
    playlists: tuple[Playlist, ...]
    artists: tuple[Artist, ...]

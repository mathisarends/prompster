from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Track:
    id: str
    title: str
    artist: str
    album: str | None = None
    year: int | None = None
    cover_url: str | None = None
    url: str | None = None


@dataclass(frozen=True, slots=True)
class Playlist:
    id: str
    name: str
    owner: str | None = None
    cover_url: str | None = None
    total_tracks: int | None = None


@dataclass(frozen=True, slots=True)
class Artist:
    id: str
    name: str
    genres: tuple[str, ...]
    followers: int | None = None
    popularity: int | None = None
    image_url: str | None = None

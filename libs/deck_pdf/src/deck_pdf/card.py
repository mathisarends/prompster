from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DeckCard:
    title: str
    artist_names: str
    link_url: str
    release_year: int | None = None
    cover_url: str | None = None

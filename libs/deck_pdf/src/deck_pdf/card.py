from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DeckCard:
    """One printable card: a QR code on the front, the answer on the back."""

    title: str
    artist_names: str
    link_url: str
    release_year: int | None = None
    cover_url: str | None = None

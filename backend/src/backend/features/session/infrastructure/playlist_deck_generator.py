from deck_pdf import DeckCard, DeckRenderer

from backend.features.session.application.ports import (
    PlaylistDeckGenerator,
    PlaylistDeckTrack,
)


class PdfPlaylistDeckGenerator(PlaylistDeckGenerator):
    def __init__(self, renderer: DeckRenderer) -> None:
        self._renderer = renderer

    async def generate(
        self,
        tracks: list[PlaylistDeckTrack],
        *,
        page_limit: int | None = None,
    ) -> bytes:
        cards = [_to_card(track) for track in tracks]
        return await self._renderer.render(cards, page_limit=page_limit)


def _to_card(track: PlaylistDeckTrack) -> DeckCard:
    return DeckCard(
        title=track.title,
        artist_names=track.artist_names,
        link_url=track.spotify_url,
        release_year=track.release_year,
        cover_url=track.cover_url,
    )

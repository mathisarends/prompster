import asyncio
import re

from deck_pdf import DeckRenderer

from backend.features.session.application.ports import PlaylistDeckTrack
from backend.features.session.infrastructure.playlist_deck_generator import (
    PdfPlaylistDeckGenerator,
)

_PAGE_OBJECT = re.compile(rb"/Type\s*/Page\b")


class TestPdfPlaylistDeckGenerator:
    def test_generate_renders_tracks_as_a_printable_deck(self) -> None:
        track = PlaylistDeckTrack(
            title="Dancing Queen",
            artist_names="ABBA",
            release_year=1976,
            spotify_url="https://open.spotify.com/track/0GjEhVFGZW8afUYGChu3Rr",
        )
        generator = PdfPlaylistDeckGenerator(renderer=DeckRenderer())

        pdf = asyncio.run(generator.generate([track], page_limit=1))

        assert pdf.startswith(b"%PDF")
        assert len(_PAGE_OBJECT.findall(pdf)) == 1

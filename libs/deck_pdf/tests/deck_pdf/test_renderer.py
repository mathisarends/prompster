import asyncio
import io
import re

import httpx
from PIL import Image

from deck_pdf.card import DeckCard
from deck_pdf.cover_art import SPOTIFY_COVER_HOSTS, HttpCoverArtLoader
from deck_pdf.renderer import DeckRenderer

_PAGE_OBJECT = re.compile(rb"/Type\s*/Page\b")
_CARDS_PER_SHEET = 15


def _cover_response(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith("missing"):
        return httpx.Response(404)
    buffer = io.BytesIO()
    image = Image.new("RGB", (64, 64), (30, 60, 220))
    image.save(buffer, format="JPEG")
    return httpx.Response(200, content=buffer.getvalue())


def _card(year: int | None, *, cover_url: str | None = None) -> DeckCard:
    return DeckCard(
        title="Dancing Queen",
        artist_names="ABBA",
        link_url="https://open.spotify.com/track/0GjEhVFGZW8afUYGChu3Rr",
        release_year=year,
        cover_url=cover_url,
    )


def _render(cards: list[DeckCard], *, page_limit: int | None = None) -> bytes:
    transport = httpx.MockTransport(_cover_response)
    cover_art_loader = HttpCoverArtLoader(SPOTIFY_COVER_HOSTS, transport)
    renderer = DeckRenderer(cover_art_loader)
    return asyncio.run(renderer.render(cards, page_limit=page_limit))


def _page_count(pdf: bytes) -> int:
    return len(_PAGE_OBJECT.findall(pdf))


class TestDeckRenderer:
    def test_render_draws_a_qr_sheet_and_an_answer_sheet(self) -> None:
        cards = [_card(1976, cover_url="https://i.scdn.co/image/cover")]

        pdf = _render(cards)

        assert pdf.startswith(b"%PDF")
        assert _page_count(pdf) == 2

    def test_render_draws_every_era_with_and_without_cover(self) -> None:
        cards = [
            _card(1969, cover_url="https://i.scdn.co/image/cover"),
            _card(1985, cover_url="https://i.scdn.co/image/cover"),
            _card(1996),
            _card(2019, cover_url="https://i.scdn.co/image/missing"),
            _card(None),
        ]

        pdf = _render(cards)

        assert _page_count(pdf) == 2

    def test_render_starts_new_sheets_after_fifteen_cards(self) -> None:
        cards = [_card(2000)] * (_CARDS_PER_SHEET + 1)

        pdf = _render(cards)

        assert _page_count(pdf) == 4

    def test_render_stops_at_the_page_limit(self) -> None:
        cards = [_card(2000)] * (_CARDS_PER_SHEET + 1)

        pdf = _render(cards, page_limit=1)

        assert _page_count(pdf) == 1

    def test_render_without_cover_loader_skips_covers(self) -> None:
        cards = [_card(1976, cover_url="https://i.scdn.co/image/cover")]
        renderer = DeckRenderer()

        pdf = asyncio.run(renderer.render(cards))

        assert pdf.startswith(b"%PDF")
        assert _page_count(pdf) == 2

import asyncio
import io
import json
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

import qrcode
import qrcode.image.svg
import typst

from deck_pdf.card import DeckCard
from deck_pdf.cover_art import CoverArt, CoverArtLoader
from deck_pdf.cover_palette import CoverPalette

_DECK_TEMPLATE = Path(__file__).parent / "deck.typ"
_FONT_DIRECTORY = Path(__file__).parent / "fonts"


class DeckRenderer:
    """Renders cards as a printable PDF: QR sheets, each followed by its answers.

    Without a cover loader every card gets a colour derived from its year.
    """

    def __init__(self, cover_art_loader: CoverArtLoader | None = None) -> None:
        self._cover_art_loader = cover_art_loader

    async def render(
        self,
        cards: Sequence[DeckCard],
        *,
        page_limit: int | None = None,
    ) -> bytes:
        covers = await self._load_covers(cards)
        return await asyncio.to_thread(_render_deck, cards, covers, page_limit)

    async def _load_covers(self, cards: Sequence[DeckCard]) -> list[CoverArt | None]:
        if self._cover_art_loader is None:
            return [None] * len(cards)
        cover_urls = [card.cover_url for card in cards]
        return await self._cover_art_loader.load(cover_urls)


class _CardAssets(TypedDict):
    title: str
    artist_names: str
    release_year: str
    qr_file: str
    cover_file: str | None
    hue: float
    saturation: float


def _render_deck(
    cards: Sequence[DeckCard],
    covers: list[CoverArt | None],
    page_limit: int | None,
) -> bytes:
    with tempfile.TemporaryDirectory() as directory:
        workspace = Path(directory)
        songs = []
        for index, card in enumerate(cards):
            song = _write_card_assets(workspace, index, card, covers[index])
            songs.append(song)

        deck_typ = workspace / "deck.typ"
        shutil.copy(_DECK_TEMPLATE, deck_typ)
        output = workspace / "deck.pdf"
        songs_json = json.dumps(songs, ensure_ascii=False)
        max_pages = "" if page_limit is None else str(page_limit)
        typst.compile(
            str(deck_typ),
            output=str(output),
            font_paths=[str(_FONT_DIRECTORY)],
            sys_inputs={"songs": songs_json, "max_pages": max_pages},
        )
        return output.read_bytes()


def _write_card_assets(
    workspace: Path,
    index: int,
    card: DeckCard,
    cover: CoverArt | None,
) -> _CardAssets:
    qr_file = f"qr_{index}.svg"
    qr_svg = _make_qr_svg_bytes(card.link_url)
    (workspace / qr_file).write_bytes(qr_svg)

    cover_file = None
    year = index if card.release_year is None else card.release_year
    palette = CoverPalette.for_year(year)
    if cover is not None:
        cover_file = f"cover_{index}.jpg"
        (workspace / cover_file).write_bytes(cover.jpeg)
        palette = cover.palette

    release_year = "" if card.release_year is None else str(card.release_year)
    return {
        "title": card.title,
        "artist_names": card.artist_names,
        "release_year": release_year,
        "qr_file": qr_file,
        "cover_file": cover_file,
        "hue": palette.hue_degrees,
        "saturation": palette.saturation,
    }


def _make_qr_svg_bytes(link_url: str) -> bytes:
    image = qrcode.make(link_url, image_factory=qrcode.image.svg.SvgPathImage)
    buffer = io.BytesIO()
    image.save(buffer)
    return buffer.getvalue()

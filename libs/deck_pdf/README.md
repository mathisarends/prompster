# deck-pdf

Renders music cards as a printable A4 PDF: a sheet of QR codes, followed by the
matching answer sheet (title, artist, year), printed double-sided and cut into
cards. Card colours come from each cover's dominant hue, or from the release
year when there is no cover.

The package knows nothing about the app that uses it. Its whole API is exported
from `deck_pdf`.

```python
from deck_pdf import SPOTIFY_COVER_HOSTS, DeckCard, DeckRenderer, HttpCoverArtLoader

renderer = DeckRenderer(HttpCoverArtLoader(SPOTIFY_COVER_HOSTS))
pdf = await renderer.render(
    [
        DeckCard(
            title="Dancing Queen",
            artist_names="ABBA",
            link_url="https://open.spotify.com/track/0GjEhVFGZW8afUYGChu3Rr",
            release_year=1976,
            cover_url="https://i.scdn.co/image/...",
        )
    ],
    page_limit=None,  # or e.g. 1 for a preview
)
```

- `DeckCard`: one card. `link_url` is what the QR code opens.
- `DeckRenderer(cover_art_loader=None)`: renders the PDF. Without a loader the
  cards are drawn without covers.
- `CoverArtLoader`: the port for fetching covers. Implement it to read covers
  from anywhere else; `CoverArt.from_image_bytes` turns raw image bytes into a
  print-sized cover with its palette.
- `HttpCoverArtLoader(allowed_hosts)`: downloads covers over HTTPS, only from
  the hosts you allow (subdomains included).

`CoverPalette` uses the same colour extraction as the frontend's `card-design.ts`, so
change both together to keep cards identical on screen and in print.

The Typst template (`deck.typ`) and the bundled fonts (OFL, see `fonts/`) ship
inside the package.

```sh
uv run --package deck-pdf pytest libs/deck_pdf/tests/
```

# Prompster screenshots

[Back to the README](../../../README.md)

![Chat beside the deck, with the player aligned to the message box](../floating-player/cards.png)

[Start screen](../floating-player/welcome.png) · [Playlist](../floating-player/playlist.png) · [Expanded deck](../floating-player/wide.png)

## Mobile

Hide the answers to show only the QR codes. Tap a card to reveal its song, artist and year.

<p align="center">
  <img src="../floating-player/qr.png" width="240" alt="QR codes with the song details hidden in the player">
  <img src="../floating-player/mobile.png" width="240" alt="Album covers and release years with the compact player below">
</p>

These screenshots use a sample deck and simulated Spotify playback.

<details>
<summary>Earlier walkthroughs and screenshots</summary>

The recordings below show the previous design. They use sample data and simulated speech recognition.

- [Building a playlist](../playlist-choreography/deck-build.mp4) · [Desktop tour](desktop-walkthrough.mp4) · [Mobile tour](mobile-walkthrough.mp4)
- [Card flip](cards-flip.gif) · [Desktop preview](desktop-preview.gif) · [Mobile preview](mobile-preview.gif)

| Desktop                                                | Mobile                              |
| ------------------------------------------------------ | ----------------------------------- |
| [01 · Login](01-login-desktop.png)                     | [08 · Studio](08-studio-mobile.png) |
| [02 · Studio](02-studio-desktop.png)                   | [09 · Chat](09-chat-mobile.png)     |
| [03 · Chat and playlist](03-chat-playlist-desktop.png) | [10 · Cards](10-cards-mobile.png)   |
| [04 · Cards](04-cards-desktop.png)                     |                                     |
| [05 · Export options](05-export-desktop.png)           |                                     |
| [06 · Library](06-library-desktop.png)                 |                                     |
| [07 · Settings](07-settings-desktop.png)               |                                     |

### Workspace and voice input

- [11 · QR side of the cards](11-qr-desktop.png)
- [12 · Expanded workspace](12-workspace-expanded.png)
- [13 · Desktop dictation preview](13-dictation-desktop.png)
- [14 · Mobile dictation preview](14-dictation-mobile.png)

### English and refreshed branding

- [15 · English studio](15-studio-desktop-en.png)
- [16 · English card workspace](16-cards-desktop-en.png)
- [17 · English mobile chat](17-chat-mobile-en.png)

</details>

<details>
<summary>Capture the frontend review set</summary>

The capture script writes the numbered screenshots in this directory. The six images in `../floating-player/` are separate.

From `frontend`, run `npm ci`, then start Vite in one terminal:

```sh
npm run dev -- --port 5175 --strictPort
```

In a second terminal, run `npm run review:capture`. `REVIEW_BASE_URL` can override
the default URL. Windows uses installed Chrome; other platforms need
`npx playwright install chromium` first. The capture script shares the browser
test fixtures, waits for fonts, checks page errors and mobile overflow, and saves
screenshots here and raw WebM recordings in `frontend/test-results/review-raw`.

With FFmpeg installed, run these commands from the repository root to produce
the portable H.264 videos and optional GIF previews:

```sh
ffmpeg -y -ss 0.5 -i frontend/test-results/review-raw/desktop.webm -c:v libx264 -preset slow -crf 25 -pix_fmt yuv420p -movflags +faststart -an docs/reviews/lit-frontend/desktop-walkthrough.mp4
ffmpeg -y -ss 0.5 -i frontend/test-results/review-raw/desktop.webm -filter_complex "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=3" -loop 0 docs/reviews/lit-frontend/desktop-preview.gif
ffmpeg -y -ss 0.5 -i frontend/test-results/review-raw/mobile.webm -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -movflags +faststart -an docs/reviews/lit-frontend/mobile-walkthrough.mp4
ffmpeg -y -ss 0.5 -i frontend/test-results/review-raw/mobile.webm -filter_complex "fps=10,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=3" -loop 0 docs/reviews/lit-frontend/mobile-preview.gif
```

The MP4 files retain the original viewport dimensions. The desktop GIF is
scaled to 960 pixels wide. Raw recordings are excluded from Git.

</details>

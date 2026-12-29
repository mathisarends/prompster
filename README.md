# prompster

> Experimental Canon branch. Deploy this API and frontend together. See the [design review and migration notes](docs/canon-experiment.md).

Turn your favourite songs into a music quiz. Scan a card to open the song in Spotify, guess the artist, title and year, then flip it to check your answer.

[![Ten music cards with album covers, release years and a floating Spotify player](docs/reviews/floating-player/wide.png)](docs/reviews/floating-player/wide.png)

## Make a deck

1. **Pick a theme.** Try *“Give me 20 sing-along hits for a ’90s party.”*
2. **Tweak the playlist.** Ask for more disco or fewer ballads, or swap individual tracks yourself.
3. **Play a round.** Hide the answers on your phone or print the double-sided PDF and cut out the cards.

<details>
<summary>See both sides of the cards on mobile</summary>

<p align="center">
  <img src="docs/reviews/floating-player/qr.png" width="210" alt="Hidden answers with a QR code on each card">
  <img src="docs/reviews/floating-player/mobile.png" width="210" alt="The same cards flipped to reveal the song, artist and year">
</p>

</details>

## Good to know

- Sign in with Spotify or Google. Prompster is available in English and German.
- Each deck holds up to 50 songs. Connect Spotify to save it as a playlist.
- Browser playback requires Spotify Premium. Otherwise, the player opens the song in Spotify.

[Setup guide](docs/getting-started.md) · [Screenshot gallery](docs/reviews/lit-frontend/README.md)

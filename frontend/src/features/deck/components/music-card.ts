import { msg, localized, str } from "@lit/localize";
import { html, LitElement, nothing, svg, unsafeCSS, type PropertyValues } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { classMap } from "lit/directives/class-map.js";
import { styleMap } from "lit/directives/style-map.js";
import QRCode from "qrcode";
import { emit } from "@shared/events";
import "@shared/ui/track-cover";
import styles from "./music-card.css?inline";
import {
  eraLabels,
  eraOf,
  paletteForYear,
  paletteFromImage,
  type CoverPalette,
} from "./card-design";

export type SongCard = {
  id: string;
  title: string;
  artist: string;
  year: number;
  spotifyUri?: string | null;
  coverUrl?: string | null;
};

/** Palettes of covers already seen, so cards keep their colour across renders. */
const palettes = new Map<string, CoverPalette>();

const stillMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

@customElement("music-card")
@localized()
export class MusicCard extends LitElement {
  @property({ attribute: false }) card?: SongCard;
  @property({ type: Number }) index = 0;
  @property({ type: Boolean }) concealed = false;
  @property({ type: Boolean, reflect: true }) flippable = false;
  @state() private palette: CoverPalette = paletteForYear(0);
  /** Covers load with CORS so their pixels can be read; a refusal retries without. */
  @state() private readable = true;
  @state() private broken = false;
  /** The other side is rendered behind the front. */
  @state() private backVisible = false;
  /** Turned over to show the other side, on hover or tap. */
  @state() private turned = false;
  /** Playing the turn that follows a switch between the two sides. */
  @state() private turning = false;
  private wantsTurn = false;
  private qr?: { path: string; size: number };

  constructor() {
    super();
    this.addEventListener(
      "pointerenter",
      (event) => event.pointerType !== "touch" && this.turn(true),
    );
    this.addEventListener(
      "pointerleave",
      (event) => event.pointerType !== "touch" && this.turn(false),
    );
  }
  private turn(over: boolean): void {
    if (!this.flippable) {
      return;
    }
    this.wantsTurn = over;
    if (!over) {
      this.turned = false;
      if (stillMotion()) {
        this.backVisible = false;
      }
      return;
    }
    this.backVisible = true;
    // Mount the other side first, so the turn starts from the front.
    void this.updateComplete.then(() =>
      requestAnimationFrame(() => (this.turned = this.wantsTurn)),
    );
  }

  private settled(event: Event): void {
    if (event.target !== event.currentTarget) {
      return;
    }
    if (event.type === "animationend") {
      this.turning = false;
    }
    if (!this.turned && !this.turning) {
      this.backVisible = false;
    }
  }

  protected willUpdate(changed: PropertyValues): void {
    if (changed.has("concealed") && this.hasUpdated && this.flippable && !stillMotion()) {
      this.backVisible = true;
      this.turning = true;
    }
    if (!changed.has("card") || !this.card) {
      return;
    }
    const { coverUrl, spotifyUri, year } = this.card;
    this.readable = true;
    this.broken = false;
    this.palette = (coverUrl && palettes.get(coverUrl)) || paletteForYear(year);
    this.qr = undefined;
    const match = spotifyUri?.match(/^spotify:track:([a-zA-Z0-9-]+)$/);
    const link = match
      ? `https://open.spotify.com/track/${match[1]}`
      : `https://open.spotify.com/search/${encodeURIComponent(this.card.title + " " + this.card.artist)}`;
    const { modules } = QRCode.create(link, { errorCorrectionLevel: "M" });
    const path = Array.from(modules.data, (dark, i) =>
      dark ? `M${(i % modules.size) + 4} ${Math.floor(i / modules.size) + 4}h1v1h-1z` : "",
    ).join("");
    this.qr = { path, size: modules.size + 8 };
  }

  private coverLoaded(event: Event): void {
    const url = this.card?.coverUrl;
    const palette = this.readable ? paletteFromImage(event.target as HTMLImageElement) : null;
    if (url && palette) {
      palettes.set(url, palette);
      this.palette = palette;
    }
  }

  private coverFailed(): void {
    if (this.readable) {
      this.readable = false;
    } else {
      this.broken = true;
    }
  }

  static styles = unsafeCSS(styles);
  render() {
    if (!this.card) {
      return html``;
    }
    const front = this.side(this.card, this.concealed);
    if (!this.flippable) {
      return front;
    }
    const action = this.concealed
      ? msg(str`Karte ${this.index + 1} aufdecken`)
      : msg(str`Karte ${this.index + 1} umdrehen`);
    const raised = { lift: true, raised: this.turned };
    return html`<div class=${classMap(raised)}>
      <div
        class=${classMap({ flipper: true, turning: this.turning })}
        @transitionend=${this.settled}
        @animationend=${this.settled}
      >
        ${front}
        ${
          this.backVisible
            ? html`<div class="back" aria-hidden="true" inert>
                ${this.side(this.card, !this.concealed)}
              </div>`
            : nothing
        }
      </div>
      <button
        class="flip"
        aria-label=${action}
        @click=${() => {
          this.turn(false);
          emit(this, "flip-card");
        }}
      ></button>
    </div>`;
  }

  private side(card: SongCard, concealed: boolean) {
    return concealed ? this.concealedSide() : this.answerSide(card);
  }

  private answerSide(card: SongCard) {
    const medium = eraOf(card.year);
    const light = `hsl(${this.palette.hue} ${this.palette.saturation * 46}% 17%)`;
    return html`<article
      class=${"answer " + medium + "-card"}
      style=${styleMap({ "--light": light })}
      aria-label=${`${card.title}, ${card.artist}, ${card.year}, ${eraLabels[medium]}`}
    >
      <div class="medium ${medium}" aria-hidden="true">
        ${
          medium === "stream"
            ? [17, 35, 57, 38, 72, 49, 26, 42, 23].map(
                (height) => html`<i style=${styleMap({ height: height + "%" })}></i>`,
              )
            : nothing
        }
      </div>
      <div class="sleeve">
        ${
          card.coverUrl && !this.broken
            ? html`<img
                src=${card.coverUrl}
                alt=""
                crossorigin=${this.readable ? "anonymous" : nothing}
                @load=${this.coverLoaded}
                @error=${this.coverFailed}
              />`
            : html`<track-cover .variant=${this.index}></track-cover>`
        }
      </div>
      <div class="details">
        <p class="title ${card.title.length > 24 ? "long" : ""}">${card.title}</p>
        <p class="artist ${card.artist.length > 21 ? "long" : ""}">${card.artist}</p>
      </div>
      <strong class="year">${card.year}</strong>
    </article>`;
  }
  private concealedSide() {
    return html`<article class="front" aria-label=${msg("Verdeckte Musik-Karte")}>
      ${this.qr ? svg`<svg class="qr" viewBox=${`0 0 ${this.qr.size} ${this.qr.size}`} role="img" aria-label=${msg("Spotify-QR-Code")} shape-rendering="crispEdges"><path d=${this.qr.path} fill="black" /></svg>` : nothing}
    </article>`;
  }
}

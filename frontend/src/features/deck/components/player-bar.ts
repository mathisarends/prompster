import { msg, localized } from "@lit/localize";
import { css, html, LitElement, nothing } from "lit";
import { customElement, property } from "lit/decorators.js";
import { styleMap } from "lit/directives/style-map.js";
import { workspaceStyles } from "@shared/styles/workspace";
import { icon } from "@shared/ui/icons";
import { emit } from "@shared/events";
import "@shared/ui/track-cover";

export type PlayerTrack = {
  title: string;
  artist: string;
  coverUrl?: string | null;
  uri: string;
  index: number;
};

const clock = (ms: number) => {
  const seconds = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
};

const setProgress = (event: Event, max: number) => {
  const input = event.target as HTMLInputElement;
  input.style.setProperty("--progress", `${(Number(input.value) / (max || 1)) * 100}%`);
};

/** Adapts the transport to the available width and delegates playback to the deck. */
@customElement("player-bar")
@localized()
export class PlayerBar extends LitElement {
  @property({ attribute: false }) track: PlayerTrack | null = null;
  @property({ type: Boolean }) playing = false;
  @property({ type: Boolean }) live = false;
  @property({ type: Boolean }) external = false;
  @property({ type: Boolean }) concealed = false;
  @property({ type: Boolean }) shuffle = false;
  @property({ type: Number }) repeatMode = 0;
  @property({ type: Boolean }) busy = false;
  @property({ type: Boolean }) hasPrevious = false;
  @property({ type: Boolean }) hasNext = false;
  @property({ type: Number }) position = 0;
  @property({ type: Number }) duration = 0;
  @property({ type: Number }) volume = 0.72;
  @property() note = "";
  private lastVolume = 0.72;

  static styles = css`
    ${workspaceStyles}
    :host {
      display: block;
      container-type: inline-size;
    }
    .bar {
      display: grid;
      grid-template-columns: minmax(0, 1fr) clamp(148px, 34%, 480px) minmax(0, 1fr);
      grid-template-areas: "now transport volume" "now progress volume";
      align-content: center;
      align-items: center;
      gap: 5px 6px;
      height: var(--player-height);
      padding: 0 12px;
      border-radius: var(--radius-panel);
      background: var(--color-player);
      border: 1px solid var(--color-composer-border);
      box-shadow: var(--shadow-player);
      backdrop-filter: blur(24px);
    }
    .external {
      position: relative;
      grid-template-areas: "now transport volume";
    }
    .now {
      grid-area: now;
      display: flex;
      align-items: center;
      gap: 7px;
      min-width: 0;
    }
    track-cover,
    .anonymous {
      display: grid;
      flex: none;
      place-items: center;
      width: clamp(30px, 7.5cqw, 52px);
      aspect-ratio: 1;
      border-radius: var(--radius-xs);
      color: var(--color-reading);
      background: var(--color-control);
    }
    .meta {
      min-width: 0;
      line-height: 1.3;
    }
    .meta strong,
    .meta span {
      display: block;
      overflow: hidden;
      white-space: nowrap;
      text-overflow: ellipsis;
    }
    .meta strong {
      display: -webkit-box;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 2;
      white-space: normal;
      overflow-wrap: anywhere;
      color: var(--color-text-strong);
      font-size: var(--font-size-caption);
      font-weight: var(--font-weight-semibold);
    }
    .meta span {
      margin-top: 2px;
      color: var(--color-muted);
      font-size: var(--font-size-micro);
    }
    .transport {
      grid-area: transport;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: clamp(0px, 1cqw - 4.5px, 10px);
    }
    .transport .icon-button {
      width: 28px;
      height: 32px;
      border-radius: var(--radius-pill);
      color: var(--color-reading);
    }
    .transport .icon-button:hover:not(:disabled) {
      color: var(--color-text-strong);
      background: none;
    }
    .transport .play {
      width: 32px;
      background: var(--color-text-strong);
      color: var(--color-inverse);
    }
    .transport .play:hover:not(:disabled) {
      color: var(--color-inverse);
      background: var(--color-reading);
    }
    .transport .icon-button:disabled {
      opacity: 0.38;
    }
    .transport .mode {
      color: var(--color-muted);
      position: relative;
    }
    .transport .mode[aria-pressed="true"] {
      color: var(--color-play);
    }
    .mode[aria-pressed="true"]::after {
      content: "";
      position: absolute;
      bottom: 1px;
      width: 3px;
      height: 3px;
      border-radius: 50%;
      background: currentColor;
    }
    .progress,
    .volume,
    .provider {
      display: flex;
      align-items: center;
      min-width: 0;
      gap: 5px;
      color: var(--color-muted);
      font-size: var(--font-size-micro);
      font-variant-numeric: tabular-nums;
    }
    .progress {
      grid-area: progress;
    }
    .provider {
      position: absolute;
      inset-inline-end: 12px;
      top: 50%;
      transform: translateY(-50%);
      padding-block: 8px;
      color: var(--color-reading);
      font-weight: var(--font-weight-medium);
    }
    .volume {
      grid-area: volume;
      justify-self: end;
      width: min(100%, 116px);
      gap: 1px;
    }
    .volume .icon-button {
      color: var(--color-reading);
    }
    @container (max-width: 378px) {
      .bar {
        grid-template-columns: minmax(0, 1fr) 92px minmax(0, 1fr);
        grid-template-areas: "now transport volume" "progress progress progress";
        gap: 6px;
        padding-inline: 12px;
      }
      .external {
        grid-template-areas: "now transport volume";
      }
      .now {
        gap: 6px;
      }
      .volume {
        width: min(100%, 92px);
      }
      .transport .mode {
        display: none;
      }
    }
    @container (max-width: 360px) {
      .bar {
        padding-inline: 9px;
        gap: 5px 2px;
      }
      .now {
        gap: 5px;
      }
      .meta strong {
        font-size: var(--font-size-micro);
      }
      track-cover,
      .anonymous {
        width: 26px;
      }
      .volume .icon-button {
        width: 26px;
      }
    }
    /* Spotify's thin range: white fill that turns green with a thumb on hover. */
    input[type="range"] {
      --fill: var(--color-text-strong);
      flex: 1;
      min-width: 0;
      height: 20px;
      margin: 0;
      background: transparent;
      appearance: none;
      cursor: pointer;
    }
    input[type="range"]:hover:not(:disabled),
    input[type="range"]:focus-visible {
      --fill: var(--color-play);
    }
    input[type="range"]:disabled {
      cursor: default;
    }
    input[type="range"]::-webkit-slider-runnable-track {
      height: 4px;
      border-radius: 2px;
      background: linear-gradient(
        to right,
        var(--fill) var(--progress),
        var(--color-player-track) var(--progress)
      );
    }
    input[type="range"]::-webkit-slider-thumb {
      width: 12px;
      height: 12px;
      margin-top: -4px;
      border: 0;
      border-radius: 50%;
      background: var(--color-text-strong);
      box-shadow: 0 2px 4px var(--color-backdrop);
      appearance: none;
      opacity: 0;
    }
    input[type="range"]:hover:not(:disabled)::-webkit-slider-thumb,
    input[type="range"]:focus-visible::-webkit-slider-thumb {
      opacity: 1;
    }
    input[type="range"]::-moz-range-track {
      height: 4px;
      border-radius: 2px;
      background: var(--color-player-track);
    }
    input[type="range"]::-moz-range-progress {
      height: 4px;
      border-radius: 2px;
      background: var(--fill);
    }
    input[type="range"]::-moz-range-thumb {
      width: 12px;
      height: 12px;
      border: 0;
      border-radius: 50%;
      background: var(--color-text-strong);
    }
  `;
  render() {
    const track = this.track;
    if (!track) {
      return nothing;
    }
    const position = this.live ? this.position : 0;
    const percent =
      this.live && this.duration ? Math.min(100, (position / this.duration) * 100) : 0;
    const url = `https://open.spotify.com/track/${encodeURIComponent(track.uri.slice("spotify:track:".length))}`;
    const repeatLabel = this.repeatMode === 2 ? msg("Titel wiederholen") : msg("Wiederholen");
    return html`<div class="bar ${this.external ? "external" : ""}">
      <div class="now" aria-live="polite">
        ${
          this.concealed
            ? html`<span class="anonymous">${icon("disc", 18)}</span>
                <div class="meta">
                  <strong>${msg("Verdeckte Musik-Karte")}</strong><span>#${track.index + 1}</span>
                </div>`
            : html`<track-cover .src=${track.coverUrl} .variant=${track.index}></track-cover>
                <div class="meta">
                  <strong title=${track.title}>${track.title}</strong
                  ><span title=${track.artist}>${track.artist}</span>
                </div>`
        }
      </div>
      <div class="transport">
        ${
          this.external
            ? nothing
            : html`<button
                class="icon-button mode"
                aria-label=${msg("Zufallswiedergabe")}
                title=${msg("Zufallswiedergabe")}
                aria-pressed=${this.shuffle}
                ?disabled=${!this.live || this.busy}
                @click=${() => emit(this, "player-shuffle")}
              >
                ${icon("shuffle", 15)}
              </button>`
        }
        <button
          class="icon-button"
          aria-label=${msg("Vorheriger Song")}
          title=${msg("Vorheriger Song")}
          ?disabled=${this.busy || !this.hasPrevious}
          @click=${() => emit(this, "player-previous")}
        >
          ${icon("previous", 16, true)}
        </button>
        ${
          this.external
            ? html`<a
                class="icon-button play"
                href=${url}
                target="_blank"
                rel="noopener noreferrer"
                aria-label=${msg("Song auf Spotify anhören")}
                title=${[msg("Song auf Spotify anhören"), this.note].filter(Boolean).join(" · ")}
              >
                ${icon("play", 17, true)}
                <span class="provider">Spotify ${icon("external", 12)}</span>
              </a>`
            : html`<button
                class="icon-button play"
                aria-label=${this.playing ? msg("Wiedergabe pausieren") : msg("Wiedergabe starten")}
                title=${this.playing ? msg("Pausieren") : msg("Abspielen")}
                ?disabled=${this.busy}
                @click=${() => emit(this, "player-toggle")}
              >
                ${this.playing ? icon("pause", 17, true) : icon("play", 17, true)}
              </button>`
        }
        <button
          class="icon-button"
          aria-label=${msg("Nächster Song")}
          title=${msg("Nächster Song")}
          ?disabled=${this.busy || !this.hasNext}
          @click=${() => emit(this, "player-next")}
        >
          ${icon("next", 16, true)}
        </button>
        ${
          this.external
            ? nothing
            : html`<button
                class="icon-button mode"
                aria-label=${repeatLabel}
                title=${repeatLabel}
                aria-pressed=${this.repeatMode !== 0}
                ?disabled=${!this.live || this.busy}
                @click=${() => emit(this, "player-repeat")}
              >
                ${icon(this.repeatMode === 2 ? "repeatOne" : "repeat", 15)}
              </button>`
        }
      </div>
      ${
        this.external
          ? nothing
          : html` <div class="progress">
                <span class="time">${clock(position)}</span>
                <input
                  type="range"
                  aria-label=${msg("Wiedergabeposition")}
                  aria-valuetext=${clock(position)}
                  min="0"
                  max=${this.duration || 1}
                  .value=${String(position)}
                  style=${styleMap({ "--progress": `${percent}%` })}
                  ?disabled=${!this.live || !this.duration}
                  @input=${(event: Event) => setProgress(event, this.duration)}
                  @change=${(event: Event) => emit(this, "player-seek", Number((event.target as HTMLInputElement).value))}
                />
                <span class="time end">${this.live ? clock(this.duration) : "0:00"}</span>
              </div>
              <div class="volume">
                <button
                  class="icon-button"
                  aria-label=${this.volume ? msg("Stummschalten") : msg("Ton einschalten")}
                  title=${this.volume ? msg("Stummschalten") : msg("Ton einschalten")}
                  @click=${() => {
                    if (this.volume) {
                      this.lastVolume = this.volume;
                    }
                    emit(this, "player-volume", this.volume ? 0 : this.lastVolume);
                  }}
                >
                  ${icon(this.volume ? "volume" : "mute", 17)}
                </button>
                <input
                  type="range"
                  aria-label=${msg("Lautstärke")}
                  min="0"
                  max="1"
                  step="0.01"
                  .value=${String(this.volume)}
                  style=${styleMap({ "--progress": `${this.volume * 100}%` })}
                  @input=${(event: Event) => setProgress(event, 1)}
                  @change=${(event: Event) => emit(this, "player-volume", Number((event.target as HTMLInputElement).value))}
                />
              </div>`
      }
    </div>`;
  }
}

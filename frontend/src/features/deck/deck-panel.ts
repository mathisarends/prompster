import { msg, localized, str } from "@lit/localize";
import { getLocale } from "@shared/i18n";
import { retryLabel } from "@shared/i18n/messages";
import { shortcutKeys, shortcutTitle } from "@shared/shortcuts";
import { css, html, LitElement, nothing, type PropertyValues } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { repeat } from "lit/directives/repeat.js";
import type {
  SessionStreamEvent,
  SpotifyTrackResponse,
  UserCurationEventResponse,
  UserMeResponse,
} from "@api/client";
import type { SessionId } from "@api/identifiers";
import type { ChatPlaylist } from "@features/chat/state/chat-reducer";
import type { Feed } from "@shared/feed";
import { pageStyles } from "@shared/styles/page";
import { icon } from "@shared/ui/icons";
import { emit } from "@shared/events";
import { DeckController } from "./deck-controller";
import { Flip } from "./choreography/flip";
import { PlaylistChoreography } from "./choreography/playlist-choreography";
import type { StageSearch } from "./choreography/stage";
import "./choreography/agent-search";
import { PlaybackController } from "@features/spotify/playback-controller";
import { OAuthController } from "@features/auth/oauth-controller";
import "@features/spotify/spotify-search";
import "./components/music-card";
import "@shared/ui/track-cover";
import "@shared/ui/deck-cover";
import "./components/player-bar";

const views = [
  { id: "playlist", icon: "playlist", label: () => msg("Playlist") },
  { id: "cards", icon: "cards", label: () => msg("Karten") },
  { id: "export", icon: "download", label: () => msg("Export") },
] as const satisfies readonly { id: string; icon: string; label: () => string }[];

@customElement("deck-panel")
@localized()
export class DeckPanel extends LitElement {
  @property() sessionId: SessionId | "" = "";
  @property({ attribute: false }) playlist: ChatPlaylist | null = null;
  @property({ attribute: false }) user!: UserMeResponse;
  @property({ attribute: false }) curationEvents: UserCurationEventResponse[] = [];
  @property({ type: Boolean }) busy = false;
  @property({ type: Boolean }) expanded = false;
  /** The running turn's events; the agent's work on the deck is staged from them. */
  @property({ attribute: false }) stream?: Feed<SessionStreamEvent>;
  @state() private tab = "playlist";
  @state() private search = false;
  @state() private concealed = false;
  @state() private flipped = new Set<string>();
  @state() private selectedUri = "";
  private deck = new DeckController(this);
  private choreography = new PlaylistChoreography(this, {
    tracks: () => this.playlist?.tracks ?? [],
    progress: (progress) => emit(this, "stage-progress", progress),
  });
  private flip = new Flip();
  /** The last search the agent showed, kept while its field closes. */
  private agentSearch: StageSearch | null = null;
  private focused: string | null = null;
  private playback = new PlaybackController(this);
  private oauth = new OAuthController(this, async () => {
    emit(this, "user-refresh");
  });
  protected willUpdate(changed: PropertyValues): void {
    if (changed.has("sessionId") || changed.has("playlist")) {
      this.deck.reset();
    }
    if (changed.has("sessionId")) {
      this.choreography.reset();
      this.selectedUri = "";
      this.search = false;
      this.concealed = false;
      this.flipped = new Set();
    }
    if (changed.has("stream")) {
      this.choreography.follow(this.stream);
    }
    if (changed.has("busy")) {
      this.choreography.setRunning(this.busy);
    }
    this.agentSearch = this.choreography.stage?.search ?? this.agentSearch;
    if (this.choreography.stage) {
      this.flip.capture(this.rows);
    }
  }
  protected updated(changed: PropertyValues): void {
    if (changed.has("tab") || changed.has("sessionId") || changed.has("search")) {
      this.renderRoot.querySelector(".body")?.scrollTo(0, 0);
    }

    this.flip.play(this.rows);
    const focus = this.choreography.stage?.focus ?? null;
    if (focus && focus !== this.focused) {
      this.renderRoot
        .querySelector(`.track[data-key="${CSS.escape(focus)}"]`)
        ?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
    this.focused = focus;
  }
  private get rows(): NodeListOf<HTMLElement> {
    return this.renderRoot.querySelectorAll<HTMLElement>(".track");
  }
  /** The deck on screen: what the agent's choreography presents, else the deck itself. */
  private get tracks() {
    return this.choreography.stage?.tracks ?? this.playlist?.tracks ?? [];
  }
  private pdfLabel(): string {
    if (this.deck.pending !== "pdf") {
      return msg("PDF herunterladen");
    }
    if (this.deck.pdfProgress === undefined) {
      return msg("PDF wird erstellt …");
    }
    const progress = new Intl.NumberFormat(getLocale(), { style: "percent" }).format(
      this.deck.pdfProgress / 100,
    );
    return msg("PDF herunterladen") + " · " + progress;
  }
  private get disabled(): boolean {
    return this.busy || !!this.deck.pending || !this.sessionId || !!this.choreography.stage;
  }
  private hiddenAnswer(id: string) {
    return this.concealed !== this.flipped.has(id);
  }
  private flipCard(id: string) {
    const next = new Set(this.flipped);
    if (!next.delete(id)) {
      next.add(id);
    }
    this.flipped = next;
  }
  private selectTab(event: KeyboardEvent): void {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) {
      return;
    }
    event.preventDefault();
    const current = views.findIndex((view) => view.id === this.tab);
    const index =
      event.key === "Home"
        ? 0
        : event.key === "End"
          ? views.length - 1
          : (current + (event.key === "ArrowRight" ? 1 : -1) + views.length) % views.length;
    this.tab = views[index].id;
    void this.updateComplete.then(() =>
      this.renderRoot.querySelector<HTMLButtonElement>(`#tab-${this.tab}`)?.focus(),
    );
  }
  private get playable() {
    return this.tracks.filter((track) => track.spotifyUri?.startsWith("spotify:track:"));
  }
  /** Standard accounts select the target of the external Spotify link locally. */
  private get current() {
    const playable = this.playable;
    const uri = this.user.spotifyPremium ? this.playback.uri : this.selectedUri;
    return playable.find((track) => track.spotifyUri === uri) ?? playable[0];
  }
  private step(offset: number): string | undefined {
    const playable = this.playable;
    const index = playable.indexOf(this.current);
    return playable[index + offset]?.spotifyUri ?? undefined;
  }
  private skip(direction: -1 | 1) {
    if (
      this.user.spotifyPremium &&
      this.playback.useDeviceOrder &&
      this.current?.spotifyUri === this.playback.uri
    ) {
      void this.playback.skip(direction);
    } else {
      this.play(this.step(direction));
    }
  }
  private play(uri: string | null | undefined): void {
    if (!uri) {
      return;
    }
    if (this.user.spotifyPremium) {
      const queue = this.playable.map((track) => track.spotifyUri!);
      void this.playback.toggle(uri, queue.slice(queue.indexOf(uri) + 1));
    } else {
      this.selectedUri = uri;
    }
  }
  private playerNote(): string {
    if (!this.user.spotifyConnected) {
      return msg("Verbinde Spotify, um hier reinzuhören.");
    }
    if (!this.user.spotifyPremium) {
      return msg("Wiedergabe im Browser benötigt Spotify Premium.");
    }
    return "";
  }
  static styles = css`
    ${pageStyles}

    :host {
      display: flex;
      flex-direction: column;
      min-height: 0;
      position: relative;
      isolation: isolate;
      --player-height: 112px;
      --player-space: calc(var(--player-height) + var(--footer-bottom) + 32px);
      border-left: 1px solid var(--color-border-subtle);
      background: var(--color-deck);
    }
    .sheet {
      container-type: inline-size;
      display: flex;
      flex-direction: column;
      flex: 1;
      min-height: 0;
      overflow: hidden;
    }
    /* Let content move behind the player, but keep the last item fully reachable. */
    .sheet:has(+ player-bar) .body {
      padding-bottom: var(--player-space);
      scroll-padding-bottom: var(--player-space);
      mask-image: linear-gradient(
        to top,
        transparent calc(var(--player-space) - 36px),
        black var(--player-space)
      );
    }
    player-bar {
      position: absolute;
      inset: auto 0 var(--footer-bottom);
      margin-inline: auto;
      width: calc(100% - 48px);
    }
    @media (max-width: 1000px) {
      :host {
        --player-height: 86px;
      }
      player-bar {
        width: calc(100% - 28px);
      }
    }
    header {
      display: flex;
      align-items: center;
      gap: 4px;
      height: var(--header-height);
      flex: none;
      padding: 0 10px 0 12px;
      box-shadow: inset 0 -1px var(--color-border-subtle);
    }
    .tabs {
      display: flex;
      align-items: center;
      flex: 1;
      min-width: 0;
      gap: 2px;
      height: 100%;
    }
    .tabs button {
      position: relative;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      height: 34px;
      padding-inline: 10px;
      border: 0;
      border-radius: var(--radius-sm);
      background: transparent;
      color: var(--color-muted);
      font-size: var(--font-size-label);
      font-weight: var(--font-weight-medium);
    }
    .tabs button:hover,
    header .icon-button[aria-expanded="true"] {
      background: var(--color-hover);
      color: var(--color-text);
    }
    .tabs button[aria-selected="true"] {
      color: var(--color-text-strong);
    }
    .tabs button[aria-selected="true"] svg {
      color: var(--color-accent);
    }
    .tabs button[aria-selected="true"]::after {
      content: "";
      position: absolute;
      bottom: -7px;
      left: 7px;
      right: 7px;
      height: 2px;
      background: var(--color-accent);
    }
    /* The agent's search field opens above the deck while it works there. */
    .agent-stage {
      position: relative;
      z-index: 2;
      flex: none;
      height: 0;
      opacity: 0;
      visibility: hidden;
      transition:
        height 0.28s ease,
        opacity 0.2s ease,
        visibility 0s 0.28s;
    }
    .agent-stage[data-open] {
      height: 56px;
      opacity: 1;
      visibility: visible;
      transition-delay: 0s;
    }
    agent-search {
      margin: 4px 16px 0;
    }
    /* Rows the agent just touched: they land, are rewritten or leave. */
    .track.added {
      animation:
        land 0.34s cubic-bezier(0.2, 0.7, 0.2, 1) backwards,
        touched 1.6s ease-out backwards;
    }
    .track.rewritten {
      animation: touched 1.6s ease-out backwards;
    }
    .track.leaving {
      overflow: hidden;
      pointer-events: none;
      animation: leave 0.34s ease-in forwards;
    }
    .caret {
      display: inline-block;
      width: 1px;
      height: 1.1em;
      margin-left: 1px;
      vertical-align: text-bottom;
      background: var(--color-accent);
    }
    @keyframes land {
      from {
        opacity: 0;
        transform: translateY(-8px);
      }
    }
    @keyframes touched {
      from {
        background: color-mix(in srgb, var(--color-accent) 18%, transparent);
      }
    }
    @keyframes leave {
      to {
        height: 0;
        opacity: 0;
        transform: translateX(16px);
      }
    }
    .body {
      flex: 1;
      min-height: 0;
      overflow-y: auto;
      padding: 0 10px 16px;
      overscroll-behavior: contain;
    }
    .body:focus-visible {
      outline-offset: -2px;
    }
    .body > .error {
      margin: 12px 8px;
    }
    .notice {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      margin: 8px 8px 16px;
      padding: 12px 14px;
      border-radius: var(--radius-control);
      background: var(--color-active);
      color: var(--color-muted);
      font-size: var(--font-size-label);
    }
    .notice .button {
      margin-left: auto;
    }
    spotify-search {
      margin: 8px 8px 16px;
    }
    .summary,
    .card-options {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 18px 8px 14px;
    }
    .summary deck-cover {
      width: 56px;
      flex: none;
      border-radius: var(--radius-control);
      box-shadow: 0 4px 12px var(--color-backdrop);
    }
    .summary div {
      flex: 1;
      min-width: 0;
    }
    .summary strong,
    .summary small {
      display: block;
      overflow: hidden;
      white-space: nowrap;
      text-overflow: ellipsis;
    }
    .summary strong {
      font-size: 18px;
      letter-spacing: var(--letter-spacing-heading);
    }
    .summary small,
    .card-options {
      font-size: var(--font-size-caption);
      color: var(--color-muted);
    }
    .summary button[aria-expanded="true"] {
      background: var(--color-accent-soft);
      color: var(--color-accent);
    }
    .list-head,
    .track {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 44px 28px;
      align-items: center;
      gap: 12px;
      padding: 0 8px;
    }
    .list-head {
      position: sticky;
      top: 0;
      z-index: 1;
      height: 36px;
      margin: 0 0 4px;
      border-bottom: 1px solid var(--color-border-subtle);
      background: var(--color-deck);
      color: var(--color-muted);
      font-size: var(--font-size-label);
    }
    .list-head span:first-child {
      padding-left: 36px;
    }
    .list-head span:nth-child(2),
    .year {
      text-align: right;
    }
    .track {
      min-height: 56px;
      border-radius: var(--radius-control);
    }
    .track:hover,
    .track:focus-within {
      background: var(--color-row-hover);
    }
    .track.active {
      background: var(--color-accent-soft);
    }
    .song {
      display: grid;
      grid-template-columns: 24px 38px minmax(0, 1fr);
      gap: 12px;
      align-items: center;
      min-width: 0;
      padding: 8px 0;
      border: 0;
      border-radius: var(--radius-control);
      text-align: left;
      background: transparent;
      color: var(--color-text);
    }
    .song:disabled {
      opacity: 1;
    }
    .song strong,
    .artist {
      display: block;
      overflow: hidden;
      white-space: nowrap;
      text-overflow: ellipsis;
      line-height: 1.45;
    }
    .song strong {
      font-size: var(--font-size-body);
      font-weight: var(--font-weight-medium);
    }
    .artist,
    .year,
    .number {
      color: var(--color-muted);
      font-size: var(--font-size-label);
    }
    .number,
    .year {
      font-family: var(--font-mono);
      font-size: var(--font-size-caption);
    }
    .number,
    .number .hover {
      display: grid;
      justify-content: center;
    }
    .track.active strong,
    .track.active .number {
      color: var(--color-accent);
    }
    .number .hover,
    .song:is(:hover, :focus-visible):enabled .rest {
      display: none;
    }
    .song:is(:hover, :focus-visible):enabled .hover {
      display: grid;
    }
    .track .icon-button {
      width: 28px;
      opacity: 0;
    }
    .track:hover .icon-button,
    .track:focus-within .icon-button {
      opacity: 1;
    }
    @media (hover: none) {
      .track .icon-button {
        opacity: 1;
      }
    }
    .bars {
      display: flex;
      align-items: flex-end;
      gap: 2px;
      height: 14px;
    }
    .bars i {
      width: 3px;
      height: 100%;
      background: var(--color-play);
      transform-origin: bottom;
      animation: bounce 0.9s ease-in-out infinite;
    }
    .bars i:nth-child(2) {
      animation-delay: -0.3s;
    }
    .bars i:nth-child(3) {
      animation-delay: -0.6s;
    }
    @keyframes bounce {
      0%,
      100% {
        transform: scaleY(0.35);
      }
      50% {
        transform: scaleY(1);
      }
    }
    .undo {
      margin: 12px 16px;
      color: var(--color-muted);
      font-size: var(--font-size-label);
    }
    .card-options {
      justify-content: space-between;
    }
    .card-options label {
      display: inline-flex;
      gap: 8px;
      align-items: center;
      cursor: pointer;
      min-height: 32px;
      color: var(--color-reading);
    }
    .card-options input {
      appearance: none;
      margin: 0;
      width: 30px;
      height: 18px;
      border-radius: var(--radius-pill);
      background: var(--color-control-hover);
      cursor: pointer;
    }
    .card-options input::after {
      content: "";
      display: block;
      width: 12px;
      height: 12px;
      background: var(--color-reading);
      border-radius: 50%;
      margin: 3px;
      transition: transform 0.15s;
    }
    .card-options input:checked {
      background: var(--color-accent);
    }
    .card-options input:checked::after {
      transform: translateX(12px);
      background: var(--color-inverse);
    }
    .cards {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
      padding-inline: 8px;
    }
    @container (min-width: 660px) {
      .cards {
        grid-template-columns: repeat(auto-fill, minmax(195px, 1fr));
      }
    }
    /* Export */
    .export {
      margin: 16px 8px 12px;
      padding: 20px;
      border: 1px solid var(--color-border);
      border-radius: var(--radius-card);
      background: var(--color-surface);
    }
    .export > svg {
      color: var(--color-muted);
    }
    .export h3 {
      margin: 12px 0 4px;
      font-size: var(--font-size-track);
    }
    .export p {
      margin: 0 0 16px;
      color: var(--color-muted);
      font-size: var(--font-size-body);
    }
    .export .button {
      margin: 4px 8px 4px 0;
    }
    .export [role="status"] {
      margin: 14px 0 0;
    }
    iframe {
      width: 100%;
      height: 440px;
      margin-top: 16px;
      border: 0;
      border-radius: var(--radius-control);
    }
    .empty {
      display: grid;
      justify-items: center;
      gap: 6px;
      padding: 64px 24px;
      color: var(--color-muted);
      text-align: center;
    }
    .empty svg {
      margin-bottom: 8px;
      color: var(--color-faint);
    }
    .empty strong {
      color: var(--color-text);
      font-weight: var(--font-weight-medium);
    }
    .empty p {
      max-width: 300px;
      margin: 0;
      font-size: var(--font-size-label);
    }
    @media (max-width: 1000px) {
      :host {
        border-left: 0;
      }
    }
    @container (max-width: 420px) {
      .tabs svg {
        display: none;
      }
    }
    @media (max-width: 1000px) {
      .expand {
        display: none;
      }
    }
    @container (max-width: 390px) {
      header {
        padding-inline: 6px;
        gap: 0;
      }
      .tabs button {
        gap: 4px;
        padding-inline: 8px;
      }
      .body {
        padding-inline: 4px;
      }
      .cards {
        gap: 9px;
      }
      .song {
        gap: 7px;
        grid-template-columns: 18px 34px minmax(0, 1fr);
      }
      .summary .button span {
        display: none;
      }
      .summary .button {
        width: 36px;
        padding: 0;
      }
    }
  `;
  private playlistView() {
    const tracks = this.tracks;
    const disabled = this.disabled;
    const current = this.current;
    const stage = this.choreography.stage;
    const covers = [
      ...new Set(tracks.flatMap((track) => (track.coverUrl ? [track.coverUrl] : []))),
    ];
    const years = tracks.map((track) => track.year);
    const start = Math.min(...years);
    const end = Math.max(...years);
    return html` <div class="summary">
        ${tracks.length ? html`<deck-cover .urls=${covers}></deck-cover>` : nothing}
        <div>
          <strong title=${this.playlist?.name ?? ""}
            >${this.playlist?.name || msg("Playlist")}</strong
          >
          <small
            >${tracks.length === 1 ? msg("1 Song") : msg(str`${tracks.length} Songs`)}
            ${tracks.length ? ` · ${start}${end > start ? "–" + end : ""}` : nothing}</small
          >
        </div>
        <button
          class="button"
          title=${msg("Songs hinzufügen")}
          aria-label=${msg("Songs hinzufügen")}
          aria-expanded=${this.search}
          ?disabled=${disabled && !this.search}
          @click=${() => (this.search = !this.search)}
        >
          ${icon(this.search ? "close" : "plus", 16)}<span
            >${this.search ? msg("Schließen") : msg("Hinzufügen")}</span
          >
        </button>
      </div>
      ${!this.user.spotifyConnected ? html`<div class="notice"><span>${msg("Verbinde Spotify für die Wiedergabe und den Playlist-Export.")}</span><button class="button primary" ?disabled=${!!this.oauth.pending} @click=${() => this.oauth.start("spotify-connect")}>${msg("Spotify verbinden")}</button></div>` : nothing}
      ${this.search && !stage ? html`<spotify-search autofocus ?disabled=${disabled} @track-select=${(event: CustomEvent<SpotifyTrackResponse>) => this.deck.add(event.detail)}></spotify-search>` : nothing}
      ${
        tracks.length
          ? html`<div class="list-head" aria-hidden="true">
              <span>${msg("Titel")}</span><span>${msg("Jahr")}</span>
            </div>`
          : nothing
      }
      <div role="list" aria-label=${msg("Songs")}>
        ${repeat(
          tracks,
          (track) => track.id,
          (track, i) => {
            const typed = stage?.rewrite?.trackId === track.id ? stage.rewrite.title : null;
            const active = current?.id === track.id;
            const sounding =
              active &&
              !!this.playback.uri &&
              this.playback.uri === track.spotifyUri &&
              !this.playback.paused;
            const label = !this.user.spotifyPremium
              ? msg(str`${track.title} auswählen`)
              : sounding
                ? msg(str`${track.title} pausieren`)
                : msg(str`${track.title} abspielen`);
            return html`<div
              class="track ${active ? "active" : ""} ${stage?.marks[track.id] ?? ""}"
              data-key=${track.id}
              role="listitem"
            >
              <button
                class="song"
                aria-label=${label}
                title=${label}
                aria-current=${active ? "true" : nothing}
                ?disabled=${this.playback.busy || !track.spotifyUri?.startsWith("spotify:track:")}
                @click=${() => this.play(track.spotifyUri)}
              >
                <span class="number">
                  <span class="rest"
                    >${sounding ? html`<span class="bars"><i></i><i></i><i></i></span>` : i + 1}</span
                  >
                  <span class="hover"
                    >${!this.user.spotifyPremium ? icon("headphones", 15) : icon(sounding ? "pause" : "play", 15, true)}</span
                  >
                </span>
                <track-cover .src=${track.coverUrl} .variant=${i}></track-cover>
                <span>
                  <strong title=${track.title}
                    >${typed ?? track.title}${typed === null ? nothing : html`<i class="caret"></i>`}</strong
                  >
                  <span class="artist" title=${track.artist}>${track.artist}</span>
                </span>
              </button>
              <span class="year">${track.year}</span>
              <button
                class="icon-button"
                title=${msg("Song entfernen")}
                aria-label=${msg(str`${track.title} entfernen`)}
                ?disabled=${disabled}
                @click=${() => this.deck.remove(track)}
              >
                ${icon("close", 16)}
              </button>
            </div>`;
          },
        )}
      </div>
      ${this.curationEvents.filter((event) => event.eventType === "track_removed").map((event) => html`<p class="undo">${msg(str`„${event.trackTitle}“ entfernt.`)} <button class="text-button" ?disabled=${disabled} @click=${() => this.deck.restore(event)}>${msg("Rückgängig")}</button></p>`)}`;
  }
  render() {
    const tracks = this.tracks;
    const disabled = this.disabled;
    const current = this.current;
    const live = !!current && current.spotifyUri === this.playback.uri;
    const note = this.playerNote();
    return html`<div class="sheet">
        <header aria-label=${msg("Deck-Arbeitsbereich")}>
          <div class="tabs" role="tablist" aria-label=${msg("Deckansicht")}>
            ${views.map(
              ({ id, label, icon: glyph }) =>
                html`<button
                  id=${`tab-${id}`}
                  role="tab"
                  aria-selected=${this.tab === id}
                  tabindex=${this.tab === id ? "0" : "-1"}
                  aria-controls="deck-content"
                  @keydown=${this.selectTab}
                  @click=${() => (this.tab = id)}
                >
                  ${icon(glyph, 16)} ${label()}
                </button>`,
            )}
          </div>
          ${this.deck.exported ? html`<a class="icon-button" href=${this.deck.exported.url} target="_blank" rel="noopener noreferrer" title=${msg("Zur Spotify-Playlist")} aria-label=${msg("Zur Spotify-Playlist")}>${icon("external", 16)}</a>` : nothing}
          <button
            class="icon-button expand"
            aria-label=${this.expanded ? msg("Geteilte Ansicht") : msg("Deck vergrößern")}
            title=${shortcutTitle(this.expanded ? msg("Geteilte Ansicht") : msg("Deck vergrößern"), "expandDeck")}
            aria-keyshortcuts=${shortcutKeys("expandDeck")}
            @click=${() => emit(this, "toggle-expand")}
          >
            ${icon(this.expanded ? "minimize" : "maximize", 15)}
          </button>
          <button
            class="icon-button"
            aria-label=${msg("Deck schließen")}
            title=${shortcutTitle(msg("Deck schließen"), "deck")}
            aria-keyshortcuts=${shortcutKeys("deck")}
            @click=${() => emit(this, "close-panel")}
          >
            ${icon("close", 16)}
          </button>
        </header>
        <div
          class="agent-stage"
          ?data-open=${!!this.choreography.stage?.search && this.tab === "playlist"}
          aria-hidden="true"
        >
          <agent-search .search=${this.agentSearch}></agent-search>
        </div>
        <section
          id="deck-content"
          class="body"
          role="tabpanel"
          tabindex="0"
          aria-labelledby=${`tab-${this.tab}`}
        >
          ${this.deck.error || this.playback.error || this.oauth.error ? html`<p class="error" role="alert">${this.deck.error || this.playback.error || this.oauth.error}</p>` : nothing}
          ${this.tab === "playlist" ? this.playlistView() : nothing}
          ${
            this.tab === "cards"
              ? html`${
                    tracks.length
                      ? html`<div class="card-options">
                          <span
                            >${tracks.length === 1 ? msg("1 Karte") : msg(str`${tracks.length} Karten`)}</span
                          >
                          <label>
                            <input
                              type="checkbox"
                              .checked=${this.concealed}
                              @change=${(event: Event) => {
                                this.concealed = (event.target as HTMLInputElement).checked;
                                this.flipped = new Set();
                              }}
                            />
                            ${msg("Auflösung verbergen")}
                          </label>
                        </div>`
                      : nothing
                  }
                  <div class="cards">
                    ${tracks.map((track, i) => html`<music-card flippable style=${`--i: ${i}`} .card=${track} .index=${i} ?concealed=${this.hiddenAnswer(track.id)} @flip-card=${() => this.flipCard(track.id)}></music-card>`)}
                  </div>`
              : nothing
          }
          ${
            this.tab === "export"
              ? html`<div class="export">
                    ${icon("layers", 20)}
                    <h3>${msg("Vom Bildschirm an den Spieltisch.")}</h3>
                    <p>
                      ${msg("Lade dein Deck als druckfertige PDF mit Musik-QR-Codes herunter.")}
                    </p>
                    <button
                      class="button primary"
                      ?disabled=${disabled || !tracks.length}
                      @click=${() => this.deck.pdf(false)}
                    >
                      ${icon("download", 15)} ${this.pdfLabel()}</button
                    ><button
                      class="button"
                      ?disabled=${disabled || !tracks.length}
                      @click=${() => this.deck.pdf(true)}
                    >
                      ${msg("Vorschau")}</button
                    >${this.deck.pdfUrl ? html`<iframe title=${msg("PDF-Kartenvorschau")} src=${this.deck.pdfUrl}></iframe>` : nothing}
                  </div>
                  <div class="export">
                    ${icon("music", 20)}
                    <h3>${msg("Deine Songs auf Spotify")}</h3>
                    <p>${msg("Erstelle eine Playlist in deinem verbundenen Spotify-Konto.")}</p>
                    <button
                      class="button"
                      ?disabled=${disabled || !tracks.length || !this.user.spotifyConnected}
                      @click=${() => this.deck.spotify()}
                    >
                      ${this.deck.pending === "spotify" ? html`${msg("Wird exportiert …")} ${this.deck.retry ? retryLabel(this.deck.retry.attempt, this.deck.retry.maxAttempts) : nothing}` : msg("Nach Spotify exportieren")}</button
                    >${this.deck.exported ? html`<p role="status">${msg("Playlist erstellt.")} <a href=${this.deck.exported.url} target="_blank" rel="noopener noreferrer">${msg("In Spotify öffnen")}</a></p>` : nothing}
                  </div>`
              : nothing
          }
          ${
            !tracks.length && this.tab !== "export"
              ? html`<div class="empty">
                  ${icon("disc", 32)}
                  <strong>${msg("Noch ist die Bühne leer.")}</strong>
                  <p>
                    ${msg("Beschreibe dein Wunschdeck im Chat oder füge einen Song über die Suche hinzu.")}
                  </p>
                </div>`
              : nothing
          }
        </section>
      </div>
      ${
        current
          ? html`<player-bar
              .track=${{ title: current.title, artist: current.artist, coverUrl: current.coverUrl, uri: current.spotifyUri!, index: tracks.indexOf(current) }}
              ?playing=${live && !this.playback.paused}
              ?live=${live}
              ?external=${!this.user.spotifyPremium}
              ?concealed=${this.tab === "cards" && this.hiddenAnswer(current.id)}
              ?busy=${this.playback.busy}
              ?hasPrevious=${!!this.step(-1) || (live && this.playback.useDeviceOrder)}
              ?hasNext=${!!this.step(1) || (live && this.playback.useDeviceOrder)}
              ?shuffle=${this.playback.shuffle}
              .repeatMode=${this.playback.repeatMode}
              @player-shuffle=${() => this.playback.changeMode("shuffle")}
              @player-repeat=${() => this.playback.changeMode("repeat")}
              .position=${this.playback.position}
              .duration=${this.playback.duration}
              .volume=${this.playback.volume}
              .note=${note}
              @player-toggle=${() => this.play(current.spotifyUri)}
              @player-previous=${() => this.skip(-1)}
              @player-next=${() => this.skip(1)}
              @player-seek=${(event: CustomEvent<number>) => this.playback.seek(event.detail)}
              @player-volume=${(event: CustomEvent<number>) => this.playback.setVolume(event.detail)}
            ></player-bar>`
          : nothing
      }`;
  }
}

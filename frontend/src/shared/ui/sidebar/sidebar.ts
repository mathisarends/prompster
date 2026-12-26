import { msg, localized, str } from "@lit/localize";
import { getLocale } from "@shared/i18n";
import { shortcutKeys, shortcutTitle } from "@shared/shortcuts";
import { css, html, LitElement, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { pageStyles } from "@shared/styles/page";
import { icon } from "@shared/ui/icons";
import { emit } from "@shared/events";
import "../brand-mark";
import "../deck-cover";
import type { SidebarEntry } from "./types";

@customElement("side-bar")
@localized()
export class Sidebar extends LitElement {
  @property({ attribute: false }) entries: SidebarEntry[] = [];
  @property() activeId = "";
  @property() path = "";
  @property() userName = "";
  @property({ type: Boolean }) loading = false;
  @property() error = "";
  @property({ type: Boolean }) spotifyConnected = false;
  @property({ type: Boolean }) spotifyPremium = false;
  @state() private search = "";
  @state() private collapsed = new Set<string>();
  static styles = css`
    ${pageStyles}
    :host {
      display: flex;
      flex-direction: column;
      height: 100%;
      background: var(--color-sidebar);
    }
    aside {
      display: flex;
      flex-direction: column;
      height: 100%;
      padding-inline: 10px;
      min-height: 0;
    }
    header,
    .nav,
    footer,
    .account,
    .search {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    header {
      height: var(--header-height);
      flex-shrink: 0;
      justify-content: space-between;
      padding: 0 2px 0 6px;
    }
    brand-mark {
      --brand-mark-size: 24px;
      font-size: 16px;
    }
    nav {
      padding-top: 10px;
    }
    .nav,
    .account {
      width: 100%;
      min-width: 0;
      border: none;
      border-radius: var(--radius-control);
      padding: 8px 10px;
      text-align: left;
      background: none;
      color: var(--color-reading);
      font-size: var(--font-size-label);
      font-weight: var(--font-weight-medium);
    }
    .nav {
      height: 36px;
    }
    .nav:hover,
    .account:hover {
      background: var(--color-hover);
    }
    .nav[aria-current="page"],
    .account.active {
      background: var(--color-active);
      color: var(--color-text-strong);
    }
    .nav svg {
      color: var(--color-reading);
    }
    kbd {
      margin-left: auto;
      color: var(--color-faint);
      font: var(--font-size-micro) var(--font-mono);
    }
    .search {
      height: 34px;
      margin: 8px 0 6px;
      gap: 4px;
      padding-inline: 10px 3px;
      border-radius: var(--radius-control);
      background: var(--color-background);
      border: 1px solid var(--color-border-subtle);
      color: var(--color-faint);
    }
    .search:focus-within {
      border-color: var(--color-focus);
    }
    .search input {
      flex: 1;
      min-width: 0;
      padding: 6px;
      border: 0;
      outline: none;
      box-shadow: none;
      background: transparent;
      color: var(--color-text);
      font-size: var(--font-size-label);
    }
    .search input::placeholder {
      color: var(--color-muted);
    }

    .decks {
      flex: 1;
      min-height: 0;
      overflow-y: auto;
    }
    .group {
      display: flex;
      align-items: center;
      gap: 6px;
      width: 100%;
      height: 32px;
      margin-top: 8px;
      padding: 0 10px;
      border: 0;
      border-radius: var(--radius-sm);
      background: none;
      color: var(--color-muted);
      font-size: var(--font-size-caption);
      font-weight: var(--font-weight-medium);
      text-align: left;
    }
    .group:enabled:hover {
      color: var(--color-text);
    }
    .group .count {
      margin-left: auto;
      font-weight: var(--font-weight-regular);
      font-variant-numeric: tabular-nums;
    }
    .group svg {
      transition: transform 0.15s;
    }
    .group[aria-expanded="true"] svg {
      transform: rotate(90deg);
    }
    .row {
      position: relative;
      margin-bottom: 1px;
      border-radius: var(--radius-sm);
    }
    .row:hover {
      background: var(--color-hover);
    }
    .row.active {
      background: var(--color-active);
    }
    .open {
      display: grid;
      grid-template-columns: 34px minmax(0, 1fr) 18px;
      align-items: center;
      gap: 9px;
      width: 100%;
      min-height: 48px;
      padding: 7px 8px;
      border: 0;
      border-radius: inherit;
      background: none;
      color: var(--color-muted);
      text-align: left;
    }
    .info {
      display: flex;
      flex-direction: column;
      min-width: 0;
      gap: 2px;
      line-height: 1.35;
    }
    .info small,
    time {
      color: var(--color-faint);
      font-size: var(--font-size-micro);
      font-weight: var(--font-weight-regular);
    }
    .row.active .info time {
      color: var(--color-muted);
    }
    .row.active deck-cover {
      outline: 1px solid var(--color-border-strong);
      outline-offset: 1px;
    }
    .title {
      color: var(--color-reading);
      font-weight: var(--font-weight-medium);
      overflow: hidden;
      white-space: nowrap;
      text-overflow: ellipsis;
      font-size: var(--font-size-label);
    }
    .row:hover .title,
    .row.active .title {
      color: var(--color-text);
    }
    .pin {
      display: flex;
      color: var(--color-favorite);
    }
    .row .icon-button {
      position: absolute;
      top: 50%;
      right: 4px;
      width: 28px;
      height: 28px;
      transform: translateY(-50%);
      background: var(--color-raised);
      opacity: 0;
    }
    .row:hover .icon-button,
    .row:focus-within .icon-button {
      opacity: 1;
    }
    .empty {
      margin: 8px 10px;
      color: var(--color-faint);
      font-size: var(--font-size-label);
      line-height: 1.7;
    }
    footer {
      border-top: 1px solid var(--color-border-subtle);
      padding-block: 9px;
      gap: 4px;
    }
    .account {
      padding: 6px;
    }
    .avatar {
      display: grid;
      place-items: center;
      flex: 0 0 32px;
      height: 32px;
      border-radius: 50%;
      background: color-mix(in srgb, var(--color-favorite) 9%, transparent);
      color: var(--color-favorite);
      font-weight: var(--font-weight-semibold);
    }
    .connected::before {
      display: inline-block;
      width: 6px;
      height: 6px;
      margin-right: 5px;
      border-radius: 50%;
      background: var(--color-play);
      content: "";
    }
    @media (hover: none) {
      .row .icon-button {
        opacity: 1;
        background: none;
        color: var(--color-faint);
      }
      .pin {
        visibility: hidden;
      }
    }
  `;
  private row(entry: SidebarEntry, date: Intl.DateTimeFormat) {
    const title = entry.title || msg("Neues Deck");
    return html`<div class="row ${this.activeId === entry.id ? "active" : ""}">
      <button
        class="open"
        aria-label=${title}
        aria-current=${this.activeId === entry.id ? "page" : nothing}
        @click=${() => emit(this, "session-select", entry.id)}
      >
        <deck-cover
          .urls=${entry.coverUrls ?? []}
          .variant=${this.entries.indexOf(entry)}
        ></deck-cover>
        <span class="info"
          ><span class="title" title=${title}>${title}</span>
          <time datetime=${entry.lastActivityAt}
            >${date.format(new Date(entry.lastActivityAt))}</time
          ></span
        >${entry.starred ? html`<span class="pin">${icon("star", 12, true)}</span>` : nothing}</button
      ><button
        class="icon-button"
        aria-label=${msg(str`Aktionen für ${title}`)}
        title=${msg(str`Aktionen für ${title}`)}
        @click=${() => emit(this, "session-menu", entry.id)}
      >
        ${icon("more", 14)}
      </button>
    </div>`;
  }
  private group(id: string, label: string, entries: SidebarEntry[]) {
    if (!entries.length) {
      return nothing;
    }
    const date = new Intl.DateTimeFormat(getLocale(), {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
    const open = !!this.search || !this.collapsed.has(id);
    return html`<button
        class="group"
        ?disabled=${!!this.search}
        aria-expanded=${open}
        @click=${() => {
          const next = new Set(this.collapsed);
          if (open) {
            next.add(id);
          } else {
            next.delete(id);
          }
          this.collapsed = next;
        }}
      >
        ${label}<span class="count">${entries.length}</span>${icon("right", 12)}
      </button>
      ${open ? entries.map((entry) => this.row(entry, date)) : nothing}`;
  }
  render() {
    const entries = this.entries.filter((entry) =>
      (entry.title || msg("Neues Deck"))
        .toLocaleLowerCase(getLocale())
        .includes(this.search.trim().toLocaleLowerCase(getLocale())),
    );
    return html`<aside aria-label=${msg("Hauptnavigation")}>
      <header>
        <brand-mark></brand-mark>
        <button
          class="icon-button"
          aria-label=${msg("Seitenleiste schließen")}
          title=${shortcutTitle(msg("Seitenleiste schließen"), "sidebar")}
          aria-keyshortcuts=${shortcutKeys("sidebar")}
          @click=${() => emit(this, "sidebar-toggle")}
        >
          ${icon("panelLeft", 16)}
        </button>
      </header>
      <nav>
        <button
          class="nav"
          aria-label=${msg("Neues Deck")}
          aria-current=${this.path === "/new" ? "page" : nothing}
          title=${shortcutTitle(msg("Neues Deck"), "newDeck")}
          aria-keyshortcuts=${shortcutKeys("newDeck")}
          @click=${() => emit(this, "navigate", "/new")}
        >
          ${icon("compose", 17)} ${msg("Neues Deck")} <kbd>${shortcutKeys("newDeck")}</kbd>
        </button>
      </nav>
      <label class="search">
        ${icon("search", 15)}
        <input
          type="search"
          aria-label=${msg("Decks durchsuchen")}
          placeholder=${msg("Decks durchsuchen")}
          .value=${this.search}
          @input=${(event: Event) => (this.search = (event.target as HTMLInputElement).value)}
        />
      </label>
      <div class="decks">
        ${this.loading ? html`<p class="empty" role="status">${msg("Sammlung wird geladen …")}</p>` : nothing}${this.error ? html`<p class="empty" role="alert">${this.error} <button class="text-button" @click=${() => emit(this, "sessions-retry")}>${msg("Erneut versuchen")}</button></p>` : nothing}
        ${this.group(
          "starred",
          msg("Favoriten"),
          entries.filter((entry) => entry.starred),
        )}
        ${this.group(
          "decks",
          msg("Decks"),
          entries.filter((entry) => !entry.starred),
        )}
        ${!entries.length && !this.loading && !this.error ? html`<p class="empty">${this.search ? msg("Keine passenden Decks.") : msg("Hier ist Platz für deine nächsten Lieblingsdecks.")}</p>` : nothing}
      </div>
      <footer>
        <button
          class="account ${this.path === "/settings" ? "active" : ""}"
          aria-label=${msg(str`${this.userName} · Konto und Einstellungen`)}
          @click=${() => emit(this, "navigate", "/settings")}
        >
          <span class="avatar">${this.userName.slice(0, 1).toLocaleUpperCase(getLocale())}</span>
          <span class="info">
            <span class="title">${this.userName}</span>
            <small class=${this.spotifyConnected ? "connected" : ""}
              >${this.spotifyConnected ? (this.spotifyPremium ? "Spotify Premium" : "Spotify") : msg("Spotify verbinden")}</small
            >
          </span>
        </button>
        <button
          class="icon-button"
          aria-label=${msg("Einstellungen")}
          title=${shortcutTitle(msg("Einstellungen"), "settings")}
          aria-keyshortcuts=${shortcutKeys("settings")}
          @click=${() => emit(this, "navigate", "/settings")}
        >
          ${icon("settings", 17)}
        </button>
      </footer>
    </aside>`;
  }
}

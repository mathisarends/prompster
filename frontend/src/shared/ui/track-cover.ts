import { css, html, LitElement } from "lit";
import { customElement, property, state } from "lit/decorators.js";

/** Original sleeve illustrations stand in for unavailable album artwork. */
@customElement("track-cover")
export class TrackCover extends LitElement {
  @property() src: string | null | undefined = null;
  @property({ type: Number }) variant = 0;
  @state() private broken = false;
  protected willUpdate(changed: Map<string, unknown>): void {
    if (changed.has("src")) {
      this.broken = false;
    }
  }
  static styles = css`
    :host {
      display: block;
      aspect-ratio: 1;
      overflow: hidden;
      border-radius: var(--radius-xs);
      background: var(--color-control);
    }
    img {
      display: block;
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
  `;
  render() {
    return this.src && !this.broken
      ? html`<img src=${this.src} alt="" loading="lazy" @error=${() => (this.broken = true)} />`
      : html`<img src=${`/sleeve-${this.variant % 4}.svg`} alt="" loading="lazy" />`;
  }
}

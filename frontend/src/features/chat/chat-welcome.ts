import { msg, localized } from "@lit/localize";
import { css, html, LitElement } from "lit";
import { customElement, property } from "lit/decorators.js";
import { workspaceStyles } from "@shared/styles/workspace";
import { icon } from "@shared/ui/icons";
import "@chat";
import { starters } from "./examples";

@customElement("studio-page")
@localized()
export class StudioPage extends LitElement {
  @property() draft = "";
  @property({ type: Boolean }) pending = false;
  private select(prompt: string): void {
    this.dispatchEvent(
      new CustomEvent("draft-change", { detail: prompt, bubbles: true, composed: true }),
    );
    this.querySelector<import("@chat").ChatComposer>("chat-composer")?.focusInput();
  }
  static styles = css`
    ${workspaceStyles}
    :host {
      display: block;
      height: 100%;
      overflow-y: auto;
    }
    /* Centred like T3's empty thread: a short headline, the composer, suggestions. */
    .content {
      display: flex;
      flex-direction: column;
      justify-content: center;
      width: min(100%, calc(var(--content-width) + 48px));
      min-height: 100%;
      margin: 0 auto;
      padding: 32px 24px 48px;
    }
    .hero {
      text-align: center;
      margin-bottom: 28px;
    }
    h1 {
      text-wrap: balance;
      letter-spacing: var(--letter-spacing-heading);
      margin: 0;
      font-size: var(--font-size-display);
      font-weight: var(--font-weight-medium);
      line-height: 1.2;
    }
    .intro {
      margin: 9px auto 0;
      max-width: 460px;
      color: var(--color-muted);
      font-size: var(--font-size-body);
      text-wrap: balance;
    }
    .starters {
      display: flex;
      gap: 4px 10px;
      flex-wrap: wrap;
      justify-content: center;
      margin-top: 16px;
    }
    .starter {
      display: flex;
      align-items: center;
      gap: 7px;
      padding: 8px 10px;
      border: 0;
      border-radius: var(--radius-control);
      background: none;
      color: var(--color-muted);
      font-size: var(--font-size-label);
      text-align: left;
    }
    .starter strong {
      font-weight: var(--font-weight-regular);
    }
    .starter:hover:not(:disabled) {
      color: var(--color-text);
      background: var(--color-hover);
    }
    .starter span {
      position: absolute;
      width: 1px;
      height: 1px;
      clip-path: inset(50%);
      overflow: hidden;
    }
    @media (max-width: 640px) {
      .content {
        padding: 32px 16px 56px;
      }
      .starters {
        flex-direction: column;
      }
    }
  `;
  render() {
    return html`<div class="content">
      <section class="hero" aria-labelledby="welcome-title">
        <h1 id="welcome-title">${msg("Jeder Hit hat seine Zeit.")} ${msg("Welche ist deine?")}</h1>
        <p class="intro">${msg("Mach aus deinen Lieblingssongs ein eigenes Kartenspiel.")}</p>
      </section>
      <slot></slot>
      <div class="starters" aria-label=${msg("Ein bisschen Inspiration für den Anfang")}>
        ${starters().map((starter) => html`<button class="starter" title=${starter.description} ?disabled=${this.pending} @click=${() => this.select(starter.prompt)}>${icon(starter.icon, 16)}<strong>${starter.title}</strong><span>${starter.description}</span></button>`)}
      </div>
    </div>`;
  }
}

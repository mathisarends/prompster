# Prompster-Frontend

Die Weboberfläche von Prompster: links der Chat, rechts das Deck mit Playlist, Karten und Export. Gebaut mit Lit 3, TypeScript, Vite und TanStack Lit Query.

## Starten

Node.js 24 und npm verwenden. Das Backend muss laufen, eine Demo-Anmeldung gibt es nicht; die [Einrichtung](../docs/getting-started.md) beschreibt beides.

```sh
npm ci
npm run dev
```

Vite leitet `/api` samt WebSocket an `http://127.0.0.1:8000` weiter. Für getrennte Origins siehe [`.env.example`](.env.example).

In Produktion braucht das Hosting einen SPA-Fallback für `/new`, `/chat/:id`, `/decks` und `/settings` sowie einen Proxy unter `/api`, der WebSocket-Upgrades samt `Origin`-Header weiterreicht.

## Aufbau

```text
src/
  app/            # Session-Gate, Routen und Layout
  api/
    client/       # erzeugter Client für REST und WebSocket
    api.ts        # `api`-Instanz mit Cookies und Session-Refresh
  features/       # auth, chat, deck, sessions, settings, spotify
  shared/         # UI-Bausteine, Styles, Übersetzungen, Tastenkürzel
  style.css       # gemeinsame Farben, Typografie und Radien
```

- Komponenten erhalten Daten als Properties und melden Absichten über typisierte `CustomEvent`s. Shared UI kennt keine Backend-Services.
- Reactive Controller besitzen asynchrone Abläufe, Abbruchsignale und Aufräumen. Dort liegt auch die Cache-Invalidierung.
- Abgemeldet ist ein Nutzer erst, wenn der Server den Refresh ablehnt (`isSignedOut`), nicht bei jedem 401.
- `features/deck/choreography/` leitet die Inszenierung der Agentenarbeit allein aus dem Session-Stream ab. „Bewegung reduzieren“ schaltet sie ab.
- Bildschirm und Druck teilen sich die Kartenregeln: `card-design.ts`, `cover/palette.py` und `deck.typ` gemeinsam ändern.
- Das Diktat nutzt die Spracherkennung des Browsers, die dessen Dienst über das Netzwerk verwenden kann. Es braucht HTTPS oder localhost. Erkanntes landet erst nach Bestätigung im Entwurf und wird nie automatisch gesendet.

## API-Client

`npm run api:generate` erzeugt Verträge und Client aus dem Backend und braucht dafür dessen uv-Umgebung. Generierte Dateien nicht von Hand bearbeiten.

`api.session.get({ sessionId })` ruft REST auf, `api.session.sendMessage(...)` öffnet einen [Stream](../docs/session-streams.md) über den Socket des Tabs. Fehler erben von `ApiError` und tragen HTTP-Status und Problem-Details.

## Prüfen

```sh
npm run lint
npm run i18n:check
npm test
npm run test:e2e
npm run build
```

Die Browser-Tests simulieren HTTP, WebSocket und Spracherkennung. Unter Windows nutzen sie das installierte Chrome, sonst einmal `npx playwright install chromium` ausführen. OAuth, Premium-Wiedergabe, Modellanbieter und Mikrofon brauchen einen Live-Test.

Neue Texte brauchen eine [Übersetzung](../docs/translations.md). Screenshots und Videos erklärt die [Review-Galerie](../docs/reviews/lit-frontend/README.md); `npm run review:choreography` nimmt den Aufbau einer Playlist auf.

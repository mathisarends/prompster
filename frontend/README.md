# Prompster frontend

Lit 3, TypeScript, Vite und TanStack Lit Query. Die Gestaltung und der
Codegenerierungsablauf basieren auf `maximus-trading/frontend`: dunkle Flächen,
Geist-Schriften, gemeinsame Design-Tokens und ein Chat mit Deck-Arbeitsbereich.
Musikkarten und ein heller grüner Akzent passen das Design an Prompster an.

## Starten

Node.js 24 und npm verwenden:

```sh
npm ci
npm run dev
```

Vite leitet `/api` an `http://127.0.0.1:8000` weiter, inklusive des Session-WebSockets.
Das vorhandene Backend muss laufen; die Anwendung enthält keine Demo-Anmeldung
oder simulierte KI-Antworten. `.env.example` dokumentiert getrennte API- und
OAuth-Origins. Im Development öffnet OAuth den Backend-Port 8000, passend zu
den vorhandenen Callback-Seiten. Cookies, erlaubte Origins und OAuth-Redirects
müssen auf dieselbe Host-Schreibweise (z. B. `127.0.0.1`) abgestimmt sein.

Produktionshosting benötigt einen SPA-Fallback für `/new`, `/chat/:id`, `/decks`
und `/settings` sowie einen Proxy unter `/api`, der WebSocket-Upgrades
(`/api/v1/sessions/rpc`) samt `Origin`-Header weiterreicht.

## Aufbau

```text
src/
  app/                     # Session-Gate, Routen und Layout
  api/
    client/                # von Canon erzeugter Client für REST und WebSocket
    api.ts                 # `api`-Instanz für HTTP und WebSocket
    session-cookies.ts     # gemeinsamer Cookie-Refresh
    identifiers.ts         # validierte Session-IDs
    queries.ts             # TanStack-Query-Optionen
    query-client.ts        # gemeinsamer Query-Cache
  features/
    auth/                  # Login-Seite und OAuth-ReactiveController
    chat/                  # Chat-Seite, ChatController, reiner Stream-Reducer
      components/          # Nachrichtenliste, Rückfragen, Anhänge
    deck/                  # Deck-Panel, DeckController, Musik-Karten, Exporte
    sessions/              # Sammlung und Query-/Mutation-Verwaltung
    settings/              # Sprache, Konto und Spotify-Verbindung
    spotify/               # Suche, PlaybackController, SDK-Service
  shared/
    i18n/                  # Locale-Auswahl, Intl-Formatierung und generierte Übersetzungen
    ui/                    # wiederverwendbare UI: Sidebar, Chat, Breadcrumb, Logo
    styles/                # native Controls, Workspace- und Seitenstile
    api/                   # Fehlertexte der Session-Streams
  style.css                # gemeinsame Farben, Typografie und Radien
```

Komponenten erhalten Daten als Properties und melden Absichten über typisierte,
bubbelnde `CustomEvent`s. Shared UI kennt keine Backend-Services. Reactive
Controller besitzen asynchrone Abläufe, Abbruchsignale und Lifecycle-Aufräumen.
Der bestehende fachliche Chat-Reducer bleibt unabhängig von Lit. Imports nutzen
`@app`, `@api`, `@features`, `@shared` und `@chat`; der Alias `@/` bleibt für
übernommene Stream- und Reducer-Module verfügbar.

## API-Client

`canon generate` erzeugt den TypeScript-Client aus der Anwendung `api` in
[canon.toml](../canon.toml). Der Backend-Export schreibt Manifest, OpenAPI
und OpenRPC nach `schema/`. Die npm-Skripte führen beide Schritte über uv aus.
Änderungen an den generierten Dateien gehen bei der nächsten Ausführung verloren.

```sh
npm run api:generate
npm run api:check
```

`api.session.get({ sessionId })` ruft HTTP auf. `await api.session.connect()`
öffnet eine Verbindung zu `/api/v1/sessions/rpc`. Der Chat verwendet sie für
eine Antwort und deren Steuerbefehle. `await socket.sendMessage(...)` liefert
nach der `$/open`-Bestätigung einen asynchronen Eventstrom. Ein Wechsel des
Decks schließt die Verbindung. Der Worker arbeitet bis zum Abschluss oder
einem expliziten `stopRun` weiter.

Importiere Client, Modelle und Fehler aus `@api/client`. Leere HTTP-Antworten
ergeben `undefined`. `exportPdf` liefert die Vorschau als `Blob`. Für Downloads
stellt `streamExportPdf` den Antwortstrom bereit. Bei bekannter Größe zeigt
die Oberfläche den Fortschritt an. Deklarierte Fehler erben von `ApiError`.
`parseSessionId` aus `@api/identifiers` prüft UUIDs aus der URL, bevor sie als
`SessionId` in die Anwendung gelangen.

Gleichzeitige 401-Antworten und fehlgeschlagene WebSocket-Handshakes teilen
sich einen Refresh. Nur ein abgelehnter Refresh gilt als Abmeldung
(`isSignedOut`). Nach einem bereits gesendeten RPC gibt es keine automatische
Wiederholung. So kann ein Verbindungsabbruch keine zweite Nachricht auslösen.

## Funktionsumfang und Prüfungen

Google-/Spotify-Anmeldung, Session-Liste, Favoriten, Umbenennen und Löschen,
Modellauswahl, Live-Chat mit Recherche-Schritten, Onboarding-Rückfragen,
Bildanhänge, Songsuche, Entfernen und Wiederherstellen von
Tracks, Spotify-Premium-Wiedergabe, PDF-Vorschau/-Download und Spotify-Export
mit Retry-Anzeige sind an die bestehenden Schnittstellen angeschlossen.

```sh
npm run build
npm run lint
npm test
npm run test:e2e
npm run i18n:check
```

Der [Integrationstest](tests/integration/canon.mjs) läuft über die Backend-Suite gegen API und Worker. Die [Versuchsdokumentation](../docs/canon-experiment.md) beschreibt den Aufbau.

Die Browser-Tests verwenden kontrollierte HTTP-Antworten und einen
WebSocket-Mock des Session-Sockets (`tests/browser/session-rpc-mock.ts`) und
prüfen Desktop sowie Mobil. Unter Windows nutzen sie installiertes Chrome;
andernfalls einmal `npx playwright install chromium` ausführen. Echte OAuth-
Provider, Spotify-Premium-Wiedergabe und Modellanbieter benötigen verbundene
Konten und einen gesonderten Live-Test.

CI prüft Formatierung, Typen, Build,
vollständige Übersetzungen, Unit- und Browser-Tests; Backend-CI prüft die
Verträge und den generierten Client.

## Mehrsprachigkeit

Deutsch und Englisch verwenden [Lit Localize im Runtime-Modus](https://lit.dev/docs/localization/runtime-mode/).
Die Sprachauswahl befindet sich ausschließlich in den Einstellungen und
wechselt die Sprache ohne Neuladen. Beim Besuch der Einstellungen bleiben das
Studio und seine Komponenten verbunden; offene Tabs, Entwürfe und Deckdaten bleiben
erhalten.

Die Reihenfolge beim Start ist: gespeicherte Auswahl unter
`prompster.locale`, erste unterstützte Browsersprache (auch `en-GB`/`de-AT`),
sonst Deutsch. Die Auswahl gilt für diesen Browser. Ohne Local Storage bleibt
das Umschalten möglich; ein fehlgeschlagenes Sprachmodul blockiert den Start nicht.
Englisch wird als separates Modul geladen. `html.lang`, Seitentitel, Beschreibung,
Zahlen, Datumsangaben, Singular/Plural und zugängliche Beschriftungen wechseln mit.

Deutsche Quelltexte stehen in `msg(...)` direkt bei der jeweiligen Ansicht.
`@localized()` aktualisiert die Lit-Komponente bei einem Sprachwechsel. Dynamische
Texte verwenden `msg(str\`… ${value} …\`)`, damit Übersetzungen Platzhalter
umstellen können. Ganze Sätze übersetzen; Textteile nicht zusammenkleben.
`msg()`beim Rendern oder in einer Funktion aufrufen, nicht einmalig auf Modulebene.

Mehrzahlformen und wiederverwendbare dynamische Texte liegen in`src/shared/i18n/messages.ts`. Nutzertexte, Songtitel, Künstler und Antworten oder
Statusbeschreibungen des Backends bleiben Inhalt und werden nicht umgeschrieben.
Die UI-Sprache ändert weder den API-Vertrag noch die Sprache bestehender Chats
oder des serverseitigen PDF-Generators.

```sh
npm run i18n:extract   # msg-Aufrufe -> locales/en.xlf; bestehende Übersetzungen bleiben erhalten
# Alle neuen <target>-Texte in locales/en.xlf übersetzen; <x>-Platzhalter beibehalten.
npm run i18n:build     # XLIFF -> src/shared/i18n/generated/en.ts + locale-codes.ts
npm run i18n:check     # Vollständigkeit, Platzhalter und Abweichungen der generierten Dateien
```

XLIFF und generierte Module werden gemeinsam eingecheckt. Generierte Dateien
nicht manuell bearbeiten. CI lehnt fehlende, leere, veraltete oder ungültige
Übersetzungen ab. Für eine weitere Sprache `targetLocales` in `lit-localize.json`
ergänzen, die Sprachauswahl und `speechLocale()` erweitern, das neue XLIFF
übersetzen und bei Bedarf weitere `Intl.PluralRules`-Kategorien ergänzen.

Browser-Tests prüfen DE/EN auf Desktop und Mobil, gespeicherte Auswahl,
Browserpräferenzen, Datumsformatierung, erhaltene Entwürfe und Tabs, Diktiersprache,
gesperrten Speicher sowie fehlgeschlagene Sprachdownloads.

## Review-Aufnahmen

Die [Review-Galerie](../docs/reviews/lit-frontend/README.md) zeigt den aktuellen
Desktop- und Mobilbereich. Frühere Videos und animierte Vorschauen sind dort
verlinkt. Mit `npm run review:capture` erstellst du die nummerierten Screenshots
und Videos mit Testdaten am laufenden Vite-Server. Die Galerie erklärt die
Voraussetzungen und die Video-Konvertierung.

`npm run review:choreography` zeichnet den Aufbau einer Playlist auf und
speichert das Video unter `test-results/choreography/`. Die
[frühere Aufnahme](../docs/reviews/playlist-choreography/deck-build.mp4)
zeigt den Ablauf im alten Design.

## Workspace, Karten und Diktieren

Der Deck-Arbeitsbereich reicht über die gesamte Fensterhöhe. Playlist, Karten
und Export sind per Tabs erreichbar (auch mit Pfeiltasten, Pos1 und Ende);
die Ansicht lässt sich vergrößern und wieder neben den Chat stellen. Auf Mobil
ersetzt das geöffnete Deck den Chat bis zum Schließen.

Während der Agent arbeitet, zeigt die Playlist-Ansicht seine Arbeit in
verfolgbarem Tempo: Die Suchanfragen werden in ein Suchfeld getippt, die Treffer
klappen als Liste über der Playlist auf, und der Agent hakt dort ab, was er
übernimmt.

Danach schließt sich die Liste, die Songs landen einzeln im Deck,
getauschte Titel werden neu geschrieben und umsortierte Zeilen gleiten an ihren
Platz.

Im Chat steht dazu jeder Tool-Aufruf als eigene Zeile; Suchen lassen sich
aufklappen und zeigen, was sie gefunden haben. Der Chat hält dabei Schritt mit
der Playlist: Ein Aufruf erscheint erst, wenn rechts seine Arbeit beginnt, und
die Antwort erst, wenn sie gezeigt ist.

`src/features/deck/choreography/` leitet diese Schritte aus den Ereignissen des
Session-Streams ab; das Backend sendet dafür nichts Zusätzliches. Staut sich
Arbeit, steigt das Tempo. Mit „Bewegung reduzieren“ entfällt die Inszenierung
und das Deck ändert sich direkt.

Die Icon-Aktionen zeigen beim Hover ihren Namen und vorhandene Tastenkürzel.
Dieselben Kürzel sind über `aria-keyshortcuts` für assistive Technik verfügbar.
`src/shared/shortcuts.ts` hält Anzeige und Tastaturbehandlung zusammen; modale
Dialoge, wiederholte Tastenereignisse, AltGr und laufende IME-Eingaben werden berücksichtigt.

| Aktion                           | Tastenkürzel                                                |
| -------------------------------- | ----------------------------------------------------------- |
| Seitenleiste umschalten          | Strg/⌘ + B                                                  |
| Neues Deck                       | Alt + N                                                     |
| Deck öffnen/schließen            | Alt + Umschalt + D                                          |
| Deck vergrößern/geteilte Ansicht | Alt + Umschalt + F                                          |
| Einstellungen                    | Strg/⌘ + ,                                                  |
| Nachricht senden                 | Enter im Textfeld; Umschalt + Enter für einen Zeilenumbruch |
| Diktat verwerfen                 | Esc im Composer                                             |

Der Player schwebt am unteren Rand des Decks auf Höhe des Composers.
Mit Spotify Premium startet er die Wiedergabe ab dem gewählten Titel
und bietet Lautstärke, Zufallswiedergabe und Wiederholung. Ohne Premium
öffnet Play den ausgewählten Titel direkt in Spotify.

Die quadratischen Karten zeigen das Albumcover mit dem Medium seiner Zeit
(LP bis 1981, Kassette bis 1991, CD bis 2007, danach Stream). Die Hintergrundfarbe
stammt aus dem Cover. Bildschirm und Druck teilen sich dieselben Regeln in
`card-design.ts`, `cover/palette.py` und `deck.typ`.

Auf der Rückseite sitzt der lokal erzeugte QR-Code auf einer matten Schallplatte.
Beim Überfahren dreht sich die Karte kurz um. Ein Klick, ein Tipp oder die
Eingabetaste wechselt die sichtbare Seite dauerhaft. Beim verdeckten Spielen
blendet auch der Player Cover, Titel und Interpret aus.

Das Mikrofon übernimmt den Ablauf aus der Referenz: Browser-Spracherkennung
(`SpeechRecognition` / `webkitSpeechRecognition`), Live-Transkription in der
ausgewählten Sprache (`de-DE` oder `en-US`),
anschließend Übernehmen oder Verwerfen. In Chrome ist dies die
[Web-Speech-Anbindung](https://developer.chrome.com/blog/voice-driven-web-apps-introduction-to-the-web-speech-api/),
keine separate Google-Cloud-API.

Erkanntes wird erst nach Bestätigung an den
Entwurf angehängt und nie automatisch gesendet. Abbrechen, Session-Wechsel, der
Besuch der Einstellungen und Unmount beenden die Aufnahme und verwerfen verspätete Events.

HTTPS bzw.
localhost, Mikrofonfreigabe und ein unterstützender Browser sind erforderlich;
die Erkennung kann den Dienst des Browsers über das Netzwerk verwenden.
Eine laufende Aufnahme behält ihre Sprache bis zum Ende; die nächste Aufnahme
verwendet die aktuelle Auswahl.

Tests und Review-Videos verwenden einen simulierten Spracherkennungsdienst,
damit sie ohne echten Mikrofonzugriff reproduzierbar sind. Ein Live-Test der
Spracherkennung mit dem eigenen Mikrofon bleibt erforderlich.

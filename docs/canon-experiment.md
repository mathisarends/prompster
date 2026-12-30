# Canon in Prompster

**Ergebnis des Experiments** auf `experimental/canon` mit
[Canon 799f0da](https://github.com/mathisarends/canon/tree/799f0da9c3497f1810e48563b791f76cb48cf902)
und Prompster ab `a00120a6`. Die Trennung von API und Worker trägt. Für
einen produktiven Wechsel würde ich zuerst das neue Socket-Protokoll
gestaffelt ausrollen und die Erneuerung der Cookies beobachten.

## Ausgangspunkte

- Der Nutzer kann einen Chat schließen, neu öffnen und den Auftrag weiter
  steuern. Die Lebensdauer des Auftrags gehört deshalb zum Worker.
- Pro Sitzung darf genau ein Auftrag laufen. PostgreSQL entscheidet über
  die Vergabe. Redis liefert Benachrichtigungen, Befehle und wiederholbare
  Ereignisse. Eine verpasste Benachrichtigung darf keinen Auftrag verlieren.
- Wartezeit auf ein Modell oder Spotify darf keine Datenbankverbindung
  blockieren. Checkpoints müssen einen Abbruch überleben.
- Der Browser besitzt HttpOnly-Cookies. Ein neuer Versuch nach abgelehntem
  Verbindungsaufbau ist sicher. Nach dem Senden könnte die erste Ausführung
  bereits laufen.

## Architekturentscheidung

[Zwei Canon-Anwendungen](../backend/src/backend/composition.py) machen die
Betriebsgrenze überprüfbar. Die API enthält 32 HTTP-Handler einschließlich
zweier Callback-Seiten sowie sieben WebSocket-Operationen. Der
[Worker](../backend/src/backend/features/session/presentation/worker.py)
hat drei Aufgaben. Er übernimmt Aufträge, verarbeitet Wecksignale und
beendet verwaiste Aufträge. Ein gemeinsamer Prozess würde bei jedem
zusätzlichen API-Replikat auch die Ausführungskapazität verändern.

`Feature` bündelt Zugriffsregeln, Fehler und Methoden. `Scoped[T]` hält die
Transaktionsgrenzen an den fachlichen Arbeitsschritten. Die statische
Prüfung erfasst beide Anwendungen. Explizite Fehlerzweige machen die
Übersetzung von Worker-Fehlern nachvollziehbar. Dynamische Fehlerpfade,
Provider-Ausfälle und Browser-Verhalten brauchen weiterhin Laufzeittests.

## Was der neue Canon-Stand vereinfacht

Die sieben Operationen verwenden eine gemeinsame
[`ws.Session`](../backend/src/backend/features/session/presentation/streams/router.py).
Das [Gate](../backend/src/backend/presentation/authentication/gate.py)
prüft Origin und Cookie vor dem Verbindungsaufbau. Canon injiziert die
Identität und schließt die Verbindung bei Ablauf auch im Leerlauf. Damit
entfallen die eigene Socket-Middleware und der Kontextspeicher für den Nutzer.

Der [Chat](../frontend/src/features/chat/chat-controller.ts) teilt eine
Verbindung zwischen Antwort und Steuerbefehlen. Anfangs bestätigte Canon
den Stream vor dem ersten Schritt des Generators. Ein sofortiger
Pausenbefehl konnte ins Leere laufen. Jetzt geben die Handler den Iterator
nach dem Datenbank-Commit zurück. Ab `$/open` kann der Client den Auftrag steuern.

Die [Cookie-Erneuerung](../frontend/src/api/session-cookies.ts) wiederholt
nur `connect()`. Bereits gesendete Aufträge bleiben davon unberührt.

Beim Spotify-Export prüft die API vor `$/open` die Kontoverknüpfung und
die Playlist. Über `Scoped[PlaylistMetadataGenerator]` lädt sie das Modell
erst danach. So erhält ein Nutzer ohne Spotify-Verbindung auch bei
fehlendem Modellschlüssel den vorgesehenen Fehler 409.

HTTP-Routen leiten Pfade mit `http.prefix()` von
[`api_v1`](../backend/src/backend/presentation/routes.py) ab.

Der PDF-Download nutzt `streamExportPdf`. Der Browser zeigt den Fortschritt
bei bekannter, unkomprimierter Übertragungslänge. Dafür macht die API
`Content-Encoding` auch bei getrennten Origins lesbar. Für den Download-Link
benötigt der Browser weiterhin einen vollständigen Blob. Die Vorschau lädt
direkt eine Seite.

## Was Canon noch besser unterstützen könnte

| Beobachtung | Lösung im Branch | Sinnvolle Erweiterung in Canon |
| --- | --- | --- |
| Der Browser teilt den Grund eines fehlgeschlagenen Handshakes nicht mit. | Ein gemeinsamer Refresh für parallele HTTP- und Socket-Anfragen. Bei Netzfehlern kann er überflüssig sein. | Eine gemeinsame Cookie-Strategie für beide Transporte. |
| Binärdaten, Redirects und OAuth-Popups haben unterschiedliche HTTP-Verträge. | Die Upload-Annotation erzeugt `Blob` und Multipart. Der [OpenAPI-Adapter](../backend/src/backend/presentation/openapi.py) ergänzt PDF, Header, Cookie-Anforderungen und Problem-Medientypen. OAuth läuft über Navigation. | Ausdrückliche Transportmetadaten für MIME-Typ, Header und ausgeschlossene Callback-Seiten. |
| FastAPI validiert Parameter vor dem Canon-Gate. Der Adapter setzt bei 401 einen Bearer-Challenge. | [HTTP-Adapter](../backend/src/backend/presentation/http.py) priorisiert fehlende Cookies bei ungültigen Eingaben und vereinheitlicht Fehlerantworten. | Authentisierung vor Eingabevalidierung und konfigurierbare Challenges. |
| Die Datenbankintegration reicht die vorhandenen Pool-Optionen nicht durch. | Ein [Dishka-Provider](../backend/src/backend/platform/database/di.py) teilt den Engine-Aufbau mit Alembic. `backend.tables` prüft die Tabellenzuständigkeit. | Eine injizierbare Engine-Factory oder zusätzliche Engine-Optionen. |
| Der Generator bildet Python-`NewType` als `string` ab. | Die UI prüft Sitzungs-UUIDs am Eingang. Track- und Event-IDs bleiben im SDK strukturell austauschbar. | Generierte nominale ID-Typen. |

Für Produktionslogs ergänzt [die lokale Integration](../backend/src/backend/logging_setup.py)
Canons Maskierung um URL-kodierte Geheimnisse, Dienstmetadaten und eine
Auswahl zulässiger Zusatzfelder. Uvicorn läuft ohne eigenes Zugriffslog.

## Wechsel und Rückweg

Die 30 dokumentierten HTTP-Operationen behalten Pfade, Verben und
Parameternamen. Die Fehlerobjekte folgen Canons `Problem`. Auf dem
unveränderten Socket-Pfad ändern sich Parameter, Ereignisse und
Abschlussnachrichten. Der neue Client erwartet vor Stream-Ereignissen
auch eine `$/open`-Bestätigung. Das [OpenRPC-Dokument](../schema/openrpc.json)
beschreibt die Methoden. Die [Backend-Anleitung](../backend/README.md)
zeigt die zugehörigen Frames.

Für einen Testbetrieb alte Aufträge abschließen lassen, API und Worker
gemeinsam wechseln und das passende Frontend ausliefern. Geöffnete Tabs
müssen neu laden. Für einen unterbrechungsfreien Übergang braucht es
vorübergehend zwei Protokollversionen oder getrennte Deployments.
Zurückrollen heißt, alle drei Komponenten gemeinsam zurückzusetzen.
Bestehende Alembic-Revisionen bleiben unverändert.

## Was der Versuch gezeigt hat

Beim zusätzlichen Test der gebauten Oberfläche in Chrome hat der Browser
die HttpOnly-Cookies selbst verwaltet. Die erste Erneuerung folgte auf ein
HTTP-401. Vor der zweiten Nachricht wurde das Zugriffscookie entfernt.
Der abgelehnte Handshake löste genau eine weitere Erneuerung aus. Nach
einem Neuladen ließ sich der Auftrag weiterverfolgen und stoppen. Im
Worker kamen insgesamt genau zwei Modellaufrufe an.

Ein zweiter Test lief mit getrennten Linux-Containern für API und Worker.
Ein abgelaufener Auftrag verschwand aus der Datenbank. Der wartende Client
erhielt über Redis und WebSocket den Fehler `session_run_interrupted`.
Beide Prozesse beendeten sich nach dem Stoppsignal mit Exitcode 0.
Auf einer leeren Datenbank meldete Alembic nach dem Upgrade auf
`0043_add_session_runs` keine Abweichung.

`canon check --require-complete` prüfte beide Anwendungen ohne offene
Pfade. Der zusätzliche Lauf von `ty check backend/src` meldete noch 159
Diagnosen gegenüber 160 auf dem Ausgangsstand. Beim Vergleich ohne
Zeilennummern kam keine neue Diagnose hinzu.

## Reproduzieren

`uv sync --locked --all-packages` und `npm --prefix frontend ci` installieren die
Abhängigkeiten. Verwende Node 24 und drei isolierte Dienste wie in der
[CI](../.github/workflows/backend-ci.yml). Setze `DB_URI` und
`TEST_POSTGRES_URI` auf dieselbe leere PostgreSQL-Testdatenbank,
`TEST_REDIS_URL` auf Test-Redis und `TEST_S3_ENDPOINT_URL` auf SeaweedFS.
Der Test erwartet den Bucket `prompster` und die lokalen Testwerte
`access` und `secret`.

```sh
uv run --package backend alembic -c backend/alembic.ini upgrade head
uv run --package backend alembic -c backend/alembic.ini check
uv run --package backend canon check --require-complete
npm --prefix frontend run api:check
uv run --directory backend pytest tests/backend/test_app.py -v
```

Der Test startet Uvicorn und den Worker, führt den echten TypeScript-Client
aus und prüft Cookie-Erneuerung, Sitzungen, PDF, Upload, Wiederverbindung
und zwei parallele Abonnements mit Steuerbefehlen auf demselben Socket.
Der Agent nutzt ein lokales Testmodell für den Titel und zwei Chatnachrichten.
Er lädt den ersten Checkpoint aus PostgreSQL.

Die Browser-Suite verwendet kontrollierte Antworten. Echte OAuth-Konten,
Spotify-Schreibzugriffe und kostenpflichtige Modellaufrufe gehören in
einen gesonderten Freigabetest.

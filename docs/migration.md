# Datenbank-Migrationen (Alembic)

## Setup

- API, Worker und Alembic verwenden dieselbe Engine-Konfiguration in
  `backend/src/backend/platform/database/di.py`. Der Dishka-Provider öffnet
  pro Arbeitsschritt eine Transaktion.
- `backend/src/backend/tables.py` importiert die ORM-Module der Features.
  `backend/migrations/env.py` verwendet deren geprüfte SQLModel-Metadaten.
  Migrationen liegen in `backend/migrations/versions`.
- `backend/alembic.ini` konfiguriert Alembic. Die Verbindung kommt
  aus `DB_URI`. Außerhalb von Compose `DB_URI` selbst setzen, z. B.
  `postgresql://<user>:<passwort>@localhost:5432/prompster`.
- Die App prüft beim Start weder Revisionen noch Schema. Vor jedem Start
  müssen deshalb `upgrade head` und `check` erfolgreich laufen. In Compose
  übernimmt das der Service `migrate`, auf den das Backend wartet.

## Tabellen ohne Datenbankverbindung prüfen

```bash
uv run --package backend python -m backend.tables
```

Der Befehl zeigt für jede Tabelle das zuständige Feature und die Ziele ihrer
Fremdschlüssel. SQLAlchemy löst die Fremdschlüssel auf. Das Modul prüft,
dass jede Tabelle genau einem registrierten Feature gehört. Die CI gibt
diese Liste vor der Migration aus. Der anschließende Befehl `check` vergleicht
das migrierte PostgreSQL-Schema mit den Modellen.

## Migrationen ausführen

Empfohlen (Compose, inkl. Retry/Recovery):

1. docker compose up --build migrate
2. Prüfen, ob erfolgreich: docker compose ps
3. Danach normal starten: docker compose up --build backend

Oder alles zusammen starten (backend wartet auf erfolgreiche Migration):

1. docker compose up --build

## Neue Migration erstellen

1. Modell in `infrastructure/orm.py` des Features ändern. Eine neue Tabelle in
   `tables=[...]` des Features eintragen, dem sie gehört (`feature.py` des
   Features, z. B. `backend/src/backend/features/session/feature.py`).
2. Revision erzeugen:
   uv run --package backend alembic -c backend/alembic.ini revision --autogenerate -m "describe_change"
   Würde sie Tabellen oder Spalten löschen, bricht der Befehl ab und nennt sie.
   Nur wenn der Datenverlust gewollt ist, vor `revision` freigeben:
   `-x allow-drop=<tabelle>,<tabelle>.<spalte>`.
3. Generierte Datei prüfen/aufräumen. Die Revisions-ID im bisherigen Schema
   (`0041_describe_change`) im Dateinamen, in `revision` und `down_revision`
   nachziehen.
4. Migration anwenden:
   uv run --package backend alembic -c backend/alembic.ini upgrade head

## Recovery bei Fehlern

- Der Compose-Service migrate hat einen Retry-Loop (20 Versuche, 3s Abstand).
- Bei temporären DB-Problemen startet er automatisch erneut (restart: on-failure).
- Scheitert danach `check`, weichen Schema und Modelle ab. Das Log nennt die
  Unterschiede; eine neue Revision gleicht sie an.
- Nach Fix erneut ausführen:
  docker compose up --build migrate

Häufiger Fehler:

- InvalidPasswordError: DB_URI-Credentials passen nicht zu POSTGRES_USER/POSTGRES_PASSWORD.
- Standardmäßig wird DB_URI im compose.yml bereits aus POSTGRES_* gebaut. Falls du DB_URI explizit setzt, muss es exakt zu den Postgres-Variablen passen.

## Nützliche Befehle

Alle mit dem Präfix `uv run --package backend alembic -c backend/alembic.ini`,
im Container genügt `alembic`:

- Auf letzte Version: `upgrade head`
- Auf eine bestimmte Revision zurück: `downgrade <revision>`
- Stand und Drift prüfen (Revisionen aktuell, Modelle = Schema): `check`
- Aktuelle Revision anzeigen: `current`

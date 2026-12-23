# Datenbank-Migrationen (Alembic über fastapi-canon)

## Setup

- Die Datenbank ist eine `fastapi-canon`-Integration (`Database`), erstellt in
  `backend/src/backend/platform/database/di.py`. Die Features melden ihre
  Tabellen über `FeatureIntegrations(tables=[...])` an; daraus setzt Canon die
  Metadata für Autogenerate und Prüfungen zusammen.
- Migrationen liegen in `backend/migrations/versions`. `backend/migrations/env.py`
  ruft nur `run_alembic_environment()` auf.
- `fastapi-canon db` liest sein Ziel (`backend.main:app`) aus
  `[tool.fastapi-canon.database]` in `backend/pyproject.toml` und die Verbindung
  aus `DB_URI`. Außerhalb von Compose `DB_URI` selbst setzen, z. B.
  `postgresql://<user>:<passwort>@localhost:5432/prompster`.
- Beim Start prüft die App, dass die Datenbank auf dem Stand der Revisionen ist,
  und startet sonst nicht. Migrationen laufen deshalb immer vor dem Backend.

## Tabellen ohne Datenbankverbindung prüfen

```bash
uv run --package backend fastapi-canon db --config backend/pyproject.toml tables
```

Der Befehl zeigt für jede Tabelle das zuständige Feature und die Ziele ihrer
Fremdschlüssel. Canon meldet doppelt registrierte Tabellen und fehlende
Fremdschlüsselziele bereits beim Zusammenstellen des Schemas. Die CI gibt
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
   uv run --package backend fastapi-canon db --config backend/pyproject.toml revision --autogenerate -m "describe_change"
   Soll eine Tabelle entfallen, nach Prüfung für jede solche Tabelle
   `--allow-drop-table <tabellenname>` an den Befehl anhängen.
3. Generierte Datei prüfen/aufräumen. Die Revisions-ID im bisherigen Schema
   (`0041_describe_change`) im Dateinamen, in `revision` und `down_revision`
   nachziehen.
4. Migration anwenden:
   uv run --package backend fastapi-canon db --config backend/pyproject.toml upgrade head

## Recovery bei Fehlern

- Der Compose-Service migrate hat einen Retry-Loop (20 Versuche, 3s Abstand).
- Bei temporären DB-Problemen startet er automatisch erneut (restart: on-failure).
- Nach Fix erneut ausführen:
  docker compose up --build migrate

Häufiger Fehler:

- InvalidPasswordError: DB_URI-Credentials passen nicht zu POSTGRES_USER/POSTGRES_PASSWORD.
- Standardmäßig wird DB_URI im compose.yml bereits aus POSTGRES_* gebaut. Falls du DB_URI explizit setzt, muss es exakt zu den Postgres-Variablen passen.

## Nützliche Befehle

Alle mit dem Präfix `uv run --package backend fastapi-canon db --config backend/pyproject.toml`:

- Auf letzte Version: `upgrade head`
- Auf eine bestimmte Revision zurück: `downgrade <revision>`
- Stand und Drift prüfen (Revisionen aktuell, Modelle = Schema): `check`

# Backend

FastAPI application behind Prompster. It serves the API under `/api/v1`, streams agent turns over a WebSocket and renders decks as PDF. Routing, jobs and code generation come from [fastapi-canon](https://github.com/mathisarends/fastapi-canon).

## Run it

Follow the [setup guide](../docs/getting-started.md) for the settings and apply the [migrations](../docs/migration.md). Then start the API and the worker, which runs the agent turns, from the repository root:

```bash
uv run --package backend fastapi-canon serve --reload
uv run --package backend fastapi-canon worker --app backend.runner:runner
```

Reload watches both libraries too. In Compose, `RELOAD=false` disables it.

## Conventions

- Each feature registers its routers and providers in `feature.py`. Others import only what its `__init__.py` exports, which never loads the HTTP layer.
- Orchestration belongs in `application/`, not in routers. `backend.presentation` holds the shared sign-in gates.
- Declare shared errors on the narrowest router. Set a route's `name` only where the handler would shadow a builtin, as in `session.list`: names become client methods.
- Type IDs such as `SessionId` as one `NewType` everywhere, so the client's compiler rejects mix-ups.
- Python code outside migrations has no comments. Docstrings only state an interface's contract or describe a tool to the model. Reasons for a design go into a README or `docs/`.
- [`smelt.yml`](smelt.yml) names the layer that may import each library. Shared fakes live in [`tests/support/doubles`](tests/support/doubles).

Images are uploaded to a stash per user, because a session may not exist yet, and move into the session once a message references them.

[Session streams](../docs/session-streams.md) explains how a turn runs, survives a closed socket and is stored.

## Check a change

```bash
uv run smelt policy check --active
uv run smelt check
uv run ruff check --no-fix --no-fix-only
uv run ruff format --check
uv run --package backend fastapi-canon check structure --require-complete
uv run --package backend fastapi-canon check composition
uv run --package backend fastapi-canon check errors
```

The Redis and checkpoint tests need `TEST_REDIS_URL` and `TEST_POSTGRES_URI`. Canon uses a temporary schema there. Everything else runs without configuration, thanks to a local default for `DB_URI`.

After an API change, regenerate the contracts in `schema/` and the TypeScript client, and commit both. CI rejects stale files.

```bash
uv run --package backend fastapi-canon generate
```

## Logs

Logs go to stderr, as JSON at INFO in production and to the console at DEBUG in development. `LOG_LEVEL` overrides the level.

- Requests log at INFO, even 5xx, so alert on `status >= 500`. A failed turn is one `job.failed` record, and a job over five minutes logs a warning.
- Match `X-Request-ID` to `request_id`. WebSocket calls share a `connection_id`.
- Canon masks `prompt`, search terms, OAuth parameters and every `SecretStr` of an `AppSettings` class. Pass other secrets to `register_secrets` and never log other private data.
- Keep Uvicorn at INFO: its WebSocket debug logs can expose cookies and messages.

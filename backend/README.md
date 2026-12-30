# Prompster backend

This experimental branch runs two [Canon](https://github.com/mathisarends/canon)
applications. See the [design review](../docs/canon-experiment.md) for the
trade-offs, compatibility changes and rollout procedure.

## Run locally

Follow the [setup guide](../docs/getting-started.md) for PostgreSQL, Redis,
S3, OAuth and model credentials. Run migrations before starting either
process. From the repository root, run these commands in separate terminals.

```sh
uv run --package backend uvicorn backend.main:app --no-access-log --reload
uv run --package backend canon run runner
```

Compose runs both processes from one image. The API reloads on source changes
unless `RELOAD=false`. Restart the worker after changing the agent or backend.
Use the ASGI entry point above for HTTP. It adds CORS, request IDs, cookie
checks for malformed requests and the production documentation policy.

## Where a change belongs

[composition.py](src/backend/composition.py) defines both graphs. The API
exposes HTTP and WebSocket methods. The runner consumes turns, listens for
queue notifications and expires abandoned leases. Each process owns its
database pool, Redis client and storage adapter. They share persisted data
and stream names.

| Feature | Owns |
| --- | --- |
| `auth` | Google and Spotify sign-in, session cookies, JWTs and refresh |
| `oauth_connections` | Connecting Spotify, encrypted tokens and refresh |
| `health` | Liveness and database readiness |
| `llm` | Model catalogue and model clients |
| `session` | Conversations, attachments, agent runs, playlist edits and exports |
| `spotify` | Search and playlist creation through the shared Spotify client |
| `user` | Profile and account deletion |

Keep domain state and rules in `domain/`. Put use cases and ports in
`application/`. Implement ports in `infrastructure/`, wiring protocols and
explicit lifetimes in `di.py`. Canon resolves concrete dependencies and
Pydantic settings. A long-lived component can obtain a shorter-lived
dependency with `Scoped[T].open()`.

In `presentation/`, use `Feature` classes to group operations with common
access requirements and errors. Transport bindings live in `router.py`,
public models in `schema.py`, conversions in `mapper.py` and exception
mappings in `errors.py`. Mirror those paths under `tests/backend/`.
Shared test doubles live in [tests/support/doubles](tests/support/doubles).

## HTTP and identity

`@http.get` and related decorators specify the full path and status.
`/health` and `/readiness` stay at the root. Product routes use `/api/v1`.
A feature named `session` and a handler named `star` expose `session.star`
and `api.session.star`. Use `@contract` for operation-specific names, errors
and access requirements. A 204 handler returns `None`.

The [authentication gates](src/backend/presentation/authentication/gate.py)
validate the access cookie for protected HTTP requests and the refresh
cookie for renewal. A gate applies even when the handler needs no user
argument. For malformed input FastAPI can reject the request before the
gate runs. The validation handler checks the required cookie before revealing
a validation problem.

Login and connection redirects run through browser navigation. Their callback
pages finish the popup flow. The runtime keeps these pages out of OpenAPI.
Production also disables the documentation routes. Clients can match
`X-Request-ID` to `request_id` in the API logs.

## A turn from enqueue to completion

1. `SessionStreams.send_message` validates parameters and stages the message.
   A short transaction stores it and queues a row in `session_runs`. A unique
   constraint allows one active turn per session.
2. Redis wakes the runner. `TurnWorker.claim` locks the oldest available row
   and commits its lease before execution. Polling covers a missed wakeup.
3. `ExecuteRun` renews the lease and publishes progress to a per-run Redis
   stream. The API forwards it. A disconnected client can replay the
   stream with `session.watch_run` and control it from another connection.
4. `Turn` saves the result while preserving concurrent user edits.
   Checkpoints commit independently. At completion the worker removes the
   queue row and closes the feed. A periodic job terminates expired leases.

A long-running model call or Spotify export holds no request transaction.
Use short scopes around database work. The
[database adapter](src/backend/platform/database/di.py) commits on success
and rolls back on failure. [Alembic](../docs/migration.md) uses the same
engine settings and validates ownership of all ORM tables.

## WebSocket protocol

All seven methods share a Canon `ws.Session` at `/api/v1/sessions/rpc`.
Before accepting a connection the `Authentication.socket_user` gate
checks the browser origin, then the access cookie. A foreign or
missing origin yields 403. Invalid or expired credentials yield 401.
Expiry closes even an idle socket with 4401 and `credentials_expired`.

| JSON-RPC method | Named parameters | Result |
| --- | --- | --- |
| `session.send_message` | `message` with camelCase fields | Session events |
| `session.complete_onboarding` | `session_id`, optional `model_id` | Session events |
| `session.watch_run` | `session_id`, `run_id` | Replayed and live session events |
| `session.export_spotify` | `session_id` | Spotify export events |
| `session.stop_run` | `session_id` | Stop the active turn |
| `session.pause_run` | `session_id` | Pause after the current step |
| `session.resume_run` | `session_id` | Resume a paused turn |

Canon sends `$/open` when the handler returns its iterator. For a new turn,
the database commit precedes this frame. Controls can now reach the queued
run before the first `$/event`. Events carry a request ID and event data.
A terminal reply contains `result: null` or an error. Declared problems
appear under `error.data`. Undeclared failures use `-32603` with `internal_error`.

`$/cancel` closes the subscription named by `params.id`. Other subscriptions
and pending commands continue. Only an explicit stop ends the underlying turn.

The chat opens one connection per turn with `api.session.connect()` and
sends controls over it. Spotify export owns a separate connection. The
client shares a cookie renewal between HTTP and socket handshakes. It retries
only the handshake. It never automatically replays an RPC.

## Logs

Production defaults to JSON at INFO, development to console output at DEBUG.
Set `LOG_LEVEL` to override it. Filter stderr for `operation.completed`.
Entries carry an operation, a transport and an outcome. WebSocket calls
also have a `connection_id`. Uvicorn stays at INFO to keep cookies and frames
out of debug logs.

[logging_setup.py](src/backend/logging_setup.py) keeps service metadata and
the agent's numeric counters. Canon masks resolved secrets. The local
policy also handles encoded secrets, credentials in URLs and sensitive
OAuth and search parameters. Keep credentials in `SecretStr` fields and
avoid putting user content into log messages.

## Contracts and checks

[canon.toml](../canon.toml) defines the TypeScript and contract targets.
`canon generate` writes the manifest, OpenAPI and OpenRPC to `schema/` and
the SDK to `frontend/src/api/client/`. Commit both directories including
their `.canon-files.json` indexes. `canon check` checks both for drift.

OpenAPI derives cookie requirements from each operation's gates. The committed
export uses default cookie names. The development server displays the
configured names. HTTP bindings declare PDF downloads and exclude OAuth
callbacks. The session gate supplies the handshake errors in OpenRPC.

```sh
npm --prefix frontend run api:generate
npm --prefix frontend run api:check
uv run --package backend canon check --require-complete
uv run --package backend python -m backend.tables
uv run smelt policy check --active
uv run ruff check --no-fix --no-fix-only
uv run ruff format --check
uv run smelt check
```

Run `uv run pytest` from `backend/`. The
[live integration test](tests/backend/test_app.py) uses the generated
TypeScript client with a real ASGI server and worker, a disposable PostgreSQL
schema, Redis and S3. See the [experiment notes](../docs/canon-experiment.md)
for its prerequisites.

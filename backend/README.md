## backend package

FastAPI application that exposes the Prompster API, wires all features together via dependency injection, and bridges the frontend with the `agent` package.

Encapsulates:

- HTTP API under `/api/v1`
- Persistent chat sessions with tool-call history (PostgreSQL via SQLModel / asyncpg)
- File storage for generated assets (S3 via obstore)
- PDF playlist deck generation (Typst + QR codes)
- Streaming agent runs over typed Canon WebSocket RPC

### features

| Feature | Responsibility |
|---|---|
| `auth` | Google OAuth flow, JWT issuance & refresh, cookie handling |
| `session` | Chat session CRUD, agent run streaming, PDF export |
| `spotify` | Spotify account connection, playlist write-back |
| `user` | User profile read / update |

Each feature registers its routers and providers in `feature.py`. Other features import only
the names its `__init__.py` exports, which never load the HTTP layer.

### Presentation layout

Start with a flat `presentation/` package. Add modules as needed.

| Module | Responsibility |
|---|---|
| `router.py` | Declare routes, inject dependencies, call the application and return mapped results |
| `schemas.py` | Define request and response models, including wire-level validation |
| `mapper.py` | Convert between application or domain values and API models |
| `gates.py` | Define reusable access requirements. The shared sign-in gates live in `backend.presentation` |
| `errors.py` | Map public exceptions to Canon Problem Details |
| `background.py` | Declare the jobs of the worker |

Keep orchestration such as resolving a Spotify link before adding a track in
`application/`. When a feature grows, split a module into the package of its role:
`session/presentation/` contains `routers/`, `schemas/` and `mappers/`, each with
modules such as `session.py`, `playlist.py` and `attachments.py`.

The session response and stream
snapshots share the models in `schemas/session.py`.
Mirror these packages under `tests/backend/features/`.

### HTTP routes

Use the handler's return type as the response model. `Router(namespace="session")` and
the handler's name form the operation ID (`session.star`) and the client method
(`api.session.star`). HTTP routes and WebSocket handlers share the namespace. Set
`name` only where the handler's name would shadow a builtin, as in `session.list`.

Omit the default HTTP 200 status and declare other statuses such as 201.
For a 204 response, use `response=CanonResponse.empty()` and return `None`.

Put shared errors in the narrowest router's `raises` list. For example,
`/sessions/{session_id}` and its playlist routes share the session lookup
and access errors. Listing and creating sessions do not inherit them.

### Authentication

`Application(prefix="/api/v1")` mounts the API while health checks stay at the root.
Protected HTTP routers and the session WebSocket use the same `signed_in` gate.
It validates the access cookie once per request or connection. Canon supplies the
result to handlers via `Inject[AuthenticatedUser]`.

`routers/http.py` applies it to every HTTP endpoint of `session`. Login stays public. Only the refresh endpoint uses
`refreshing_session`, which accepts the refresh cookie independently of the access cookie.

### Access logs

Prompster and Canon default to JSON at INFO in production and console output
at DEBUG in development. Override with `LOG_LEVEL`. Dependencies default to WARNING.
Match `X-Request-ID` to `request_id` in logs. WebSocket RPCs share a `connection_id`.

Production records identify the service as `prompster` and include the installed
backend version, `ENV` and a per-process `service_instance_id`. Canon masks OAuth
callback parameters (`code`, `state`) and search terms (`q`, `query`) in URLs,
even in exceptions.

Log `structlog` fields. Canon masks `prompt`; never log other private data.

Settings classes inherit `AppSettings` in `env.py`. Canon then masks every loaded
`SecretStr` anywhere in its log output, also when URL-encoded. `SpotifyCredentials`
comes from a library, so its provider calls `register_secrets`.

`fastapi-canon serve` masks secrets during startup and disables duplicate access logs.
Uvicorn stays at INFO because its WebSocket debug logs can expose cookies and messages.

Logs go to stderr. Filter `fastapi_canon.access` for requests, `service.*` for startup
and shutdown and `fastapi_canon.operations.jobs` for the worker.

Requests log at INFO, even 5xx: alert on `status >= 500`. Aborted ones are WARNING.
A failed turn is one `job.failed` record with traceback. Jobs over five minutes log
a warning.

### architecture checks

Run the workspace policy from the repository root:

```bash
uv run smelt policy check --active
uv run ruff check --no-fix --no-fix-only
uv run ruff format --check
uv run smelt check
uv run --package backend fastapi-canon check structure --require-complete
uv run --package backend fastapi-canon check composition
uv run --package backend fastapi-canon check errors
```

[`fastapi-canon.toml`](../fastapi-canon.toml) checks the feature structure, both processes and feature registration.

Commit hooks and CI check the workspace.
The matching agent skill lives in [`.agents/skills/smelt`](../.agents/skills/smelt).

Each SDK has an owner under `architecture.importers` in [`smelt.yml`](../smelt.yml), so
for example only the spotify feature's infrastructure handles `spotifyify` types.
Fakes for ports that several test modules need live in
[`tests/support/doubles`](tests/support/doubles).

Python code outside the migrations carries no comments, and docstrings only where an
interface states its contract or a tool describes itself to the model. Put the meaning into names, types
and tests, the reason of a `type: ignore` behind its directive, and the reasons of a
design into this file or the README of the library.

### session streams over WebSocket RPC

Agent runs and Spotify exports are message streams on one authenticated
WebSocket, `/api/v1/sessions/rpc`. A client opens a single socket and
multiplexes every stream over it; each stream names its session in its params.
The session feature declares its handlers on `Router(namespace="session")`. The
router that includes it owns the `WebSocket`.

| Stream | Params | Events |
|---|---|---|
| `session.send_message` | `SendMessageParams` | `SessionStreamEvent` |
| `session.complete_onboarding` | `CompleteOnboardingParams` | `SessionStreamEvent` |
| `session.watch_run` | `WatchRunParams` | `SessionStreamEvent` |
| `session.export_spotify` | `ExportSpotifyParams` | `SpotifyExportEvent` |

| Method | Params | Effect on the running turn |
|---|---|---|
| `session.stop_run` | `SessionRunParams` | ends it now and cancels its current step |
| `session.pause_run` | `SessionRunParams` | pauses it once its current step ends |
| `session.resume_run` | `SessionRunParams` | continues a paused turn |

The API queues a turn in `session_runs`, one per session. The `runner` worker
claims it atomically, renews its lease and appends events to Redis.
The turn outlives its socket and `session.watch_run` rejoins it. Without a running turn a method
does nothing; the stream reports what it changed.

`requires=allowed_origin & signed_in` checks the WebSocket origin before reading
the access cookie. Browsers send cookies on cross-site handshakes and CORS does
not cover WebSockets. A missing or foreign origin returns 403. A missing, invalid
or expired credential returns 401. Both rejections appear in OpenRPC. The
`expires_at` callback closes an open socket with `credentials_expired` when
the access token expires.

Params are validated when a stream opens (`validation_error`). Canon ends a
stream with `complete: true`, or with `complete: false` and the declared problem
in `error.data.problem` (`raises=`, reusing the HTTP `Error` declarations).
Undeclared failures return JSON-RPC error `-32603` with
`data.code = "internal_error"` and no problem details.

Each message stream gets its own Dishka request scope. Cancelling it closes the
application stream and cancels pending export tasks before the scope is
released. Errors shared by all operations are declared once on the namespaced router.
On the router that owns the socket, `raises=` would also promise them for the handshake.

Nothing holds a database connection while the model or Spotify works. `Turn` and
`SpotifyExport` load in one `UnitOfWork[SessionRepository].open()` block and save in
another, each one transaction.

A turn is stored once, at its end; only its message is stored when
queued. `Session.adopt_edits_made_during_turn` keeps what the user renamed, starred
or added meanwhile.

Agent streams also declare missing tracks and playlist limits. A playlist that
already exceeds the limit in storage indicates invalid persisted data. Only a
change that would exceed the limit produces a public track limit conflict.

The app-scoped agent runner receives `Scoped[AgentCheckpoints]` and opens it for
each load and save, so a completed checkpoint survives cancellation of the
surrounding turn.
The checkpoint and Redis tests need `TEST_POSTGRES_URI` and `TEST_REDIS_URL`.
Canon creates and removes a separate schema in that test database.

The handlers live in `src/backend/features/session/presentation/`:

- `routers/streams.py` declares the stream and method handlers.
- `routers/socket.py` owns the socket's path and its origin and sign-in checks.
- `schemas/streams/params.py` defines method and stream parameters.
- `schemas/streams/` also defines the event payloads using `Schema` and camelCase wire names.
- `event_stream.py`, `mappers/events.py` and `spotify_export.py` adapt application events and export progress.

`SpotifyExport.validate_and_plan` runs before any Spotify write, so domain errors end
the stream before it changes a playlist. The Spotify client reports retries through a
synchronous hook deep inside an awaited request. `forward_retries_to` keeps the
receiving queue in a `ContextVar`, which reaches the worker task of the export without
passing it through the application layer.

Python modules use absolute imports. Relative imports are reserved for package
exports in `__init__.py`.

The OpenAPI and OpenRPC contracts in `schema/` and the TypeScript client in
`frontend/src/api/client/` are generated from `fastapi-canon.toml`:

```bash
uv run --package backend fastapi-canon generate
uv run --package backend fastapi-canon generate --check --diff
```

From `frontend/`, the equivalent commands are `npm run api:generate` and
`npm run api:check`. Commit contracts and client together; the CI check rejects
stale generated files.

The client covers REST and the socket. It opens one socket per tab with the first
stream and consumes each stream as a typed async iterable; an `AbortSignal` cancels
a stream. Streams are commands, so the client does not reconnect them.
`frontend/src/api/api.ts` renews the session cookie once for REST and the handshake.

IDs such as `SessionId` are one `NewType` for HTTP models, socket params and events.
The compiler then rejects a mix-up in the client.

### platform

- **Database** — async PostgreSQL via `asyncpg` + SQLModel ORM + Alembic
  [migrations](../docs/migration.md), which must run before the app starts.
  Deployments and Compose set `DB_URI`; Canon selects `asyncpg` for a plain
  `postgresql://` URI. The local default lets tests and codegen import the app
  without configuration.
- **Storage** — S3-compatible object storage via `obstore` (SeaweedFS locally). Images
  are uploaded to a stash per user, because a session may not exist yet, and move into
  the session once a message references them.
- **Streams** — Redis streams (`REDIS_URL`) between API and worker.
- **DI** — `dishka` async container with per-request scoping

### running

```bash
uv run --package backend fastapi-canon serve --reload
```

Run from the repository root with database, JWT, OAuth, S3 and Redis settings.
Turns run in `fastapi-canon worker --app backend.runner:runner`.
Reload watches both libraries too. Disable it in Compose with `RELOAD=false`.

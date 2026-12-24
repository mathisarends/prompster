## backend package

FastAPI application that exposes the Prompster API, wires all features together via dependency injection, and bridges the frontend with the `agent` package.

Encapsulates:

- HTTP API under `/api/v1` with `dishka` DI container
- Google OAuth 2.0 authentication + JWT session management
- Persistent chat sessions with tool-call history (PostgreSQL via SQLModel / asyncpg)
- File storage for generated assets (S3 via obstore)
- Spotify integration (OAuth token management, playlist creation)
- PDF playlist deck generation (Typst + QR codes)
- Streaming agent runs over typed Canon WebSocket RPC

### features

| Feature | Responsibility |
|---|---|
| `auth` | Google OAuth flow, JWT issuance & refresh, cookie handling |
| `session` | Chat session CRUD, agent run streaming, PDF export |
| `spotify` | Spotify account connection, playlist write-back |
| `user` | User profile read / update |

Each feature registers its routers and providers in `feature.py`.
The app assembles these registrations without making subpackage imports load the HTTP layer.

### Presentation layout

Start with a flat `presentation/` package. Add modules as needed.

| Module | Responsibility |
|---|---|
| `router.py` | Declare routes, inject dependencies, call the application and return mapped results |
| `schema.py` | Define request and response models, including wire-level validation |
| `mapper.py` | Convert between application or domain values and API models |
| `gate.py` | Define reusable access requirements, such as the shared gate in `auth/presentation/authentication/` |
| `errors.py` | Map public exceptions to Canon Problem Details |

Keep orchestration such as resolving a Spotify link before adding a track in
`application/`. When a feature grows, group related routes and models under
the same package. For example, `session/presentation/` contains `sessions/`,
`playlist/`, `attachments/` and `streams/`.

Its top-level router groups the
HTTP endpoints. Shared entry models and mapping live one level above the
groups so the session response and stream snapshots use the same wire format.
Mirror these packages under `tests/backend/features/`.

### HTTP routes

Use the handler's return type as the response model and its name as the
operation ID. Keep an explicit `operation_id` when the public ID differs.
Omit the default HTTP 200 status and declare other statuses such as 201.
For a 204 response, use `response=CanonResponse.empty()` and return `None`.

Put shared errors in the narrowest router's `raises` list. For example,
`/sessions/{session_id}` and its playlist routes share the session lookup
and access errors. Listing and creating sessions do not inherit them.

### Authentication

`Composition(prefix="/api/v1")` mounts the API while health checks stay at the root.
Protected HTTP routers and the session WebSocket use the same `signed_in` gate.
It validates the access cookie once per request or connection. Canon supplies the
result to handlers via `Inject[AuthenticatedUser]`.

The session router uses
`include_routers` so even the schema endpoint, which takes no user argument,
requires authentication. Login stays public. Only the refresh endpoint uses
`refreshing_session`, which accepts the refresh cookie independently of the access cookie.

### Access logs

Canon writes JSON in production and console output in development. `LOG_LEVEL`
controls Prompster and Canon logs (defaults to INFO in production and DEBUG in
development). Dependencies default to WARNING. The browser can read the
`X-Request-ID` response header and match it to `request_id` in the logs.
WebSocket connections have a `connection_id` shared by their RPC requests.

Production records identify the service as `prompster` and include the installed
backend version, `ENV` and a per-process `service_instance_id`. Canon keeps the
agent's `requested`, `added`, `track_count` and `concerns` counters. It masks
OAuth callback parameters (`code`, `state`) and search terms (`q`, `query`) in
URLs, including those in exception messages.

`LogSecretSettings` in `env.py` lists the application's secrets. Canon masks
their values anywhere in its log output, also when URL-encoded. Add new secrets
there. Values shorter than 8 characters are skipped because they would mask
ordinary text.

In production Canon also detaches Uvicorn's own log handlers. Uvicorn reports
unhandled exceptions itself, so its plain-text traceback would bypass this masking.
Uvicorn logs as a dependency from `WARNING` on, so its startup lines and
connection events are missing there.

### architecture checks

Run the workspace policy from the repository root:

```bash
uvx --python 3.14 --from smelt-cli==0.34.0 smelt check --strict-coverage --fail-on warning
uv run --package backend fastapi-canon check composition --app backend.main:app --fail-on warning
uv run --package backend fastapi-canon check errors backend/src --strict --require-complete
```

The commit hook checks staged changes and CI checks the full workspace.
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
The session feature declares its handlers on `WebSocketNamespace("session")` and
serves them with one `WebSocket`.

| Stream | Params | Events |
|---|---|---|
| `session.send_message` | `SendMessageParams` | `SessionStreamEvent` |
| `session.complete_onboarding` | `CompleteOnboardingParams` | `SessionStreamEvent` |
| `session.export_spotify` | `ExportSpotifyParams` | `SpotifyExportEvent` |

| Method | Params | Effect on the running turn |
|---|---|---|
| `session.stop_run` | `SessionRunParams` | ends it now and cancels its current step |
| `session.pause_run` | `SessionRunParams` | pauses it once its current step ends |
| `session.resume_run` | `SessionRunParams` | continues a paused turn |

`ActiveRuns` holds the turns of one process, at most one per session. A turn lives as
long as the stream that started it, so a method reaches the turn only over the socket
that streams it. Without a running turn a method does nothing; the stream reports what
it changed.

`requires=[allowed_origin, signed_in]` checks the WebSocket origin before reading
the access cookie. Browsers send cookies on cross-site handshakes and CORS does
not cover WebSockets. A missing or foreign origin returns 403. A missing, invalid
or expired credential returns 401. Both rejections appear in OpenRPC. The
`expires_at` callback closes an open socket with `credentials_expired` when
the access token expires.

Params are validated when a stream opens (`invalid_params`). Canon ends a
stream with `complete: true`, or with `complete: false` and the declared problem
in `error.data.problem` (`raises=`, reusing the HTTP `Error` declarations).
Undeclared failures return JSON-RPC error `-32603` with
`data.code = "internal_error"` and no problem details.

Each message stream gets its own Dishka request scope. Cancelling it closes the
application stream and cancels pending export tasks before the scope is
released. Errors shared by all operations are declared once on the namespace.
On the socket, `raises=` would also promise them for the handshake.

A stream holds no database connection while the model or Spotify works.
`Conversation` and `SpotifyExport` open a `ServiceScope[SessionRepository]` to load and
another to save. A turn claims the session before it loads it, so it never starts from
a stale copy.

A turn is stored once, at its end, so a failed or cancelled turn leaves the session
untouched. `Session.adopt_edits_made_during_turn` keeps what the user renamed, starred
or added meanwhile.

Agent streams also declare missing tracks and playlist limits. A playlist that
already exceeds the limit in storage indicates invalid persisted data. Only a
change that would exceed the limit produces a public track limit conflict.

The app-scoped agent runner receives `Scoped[LoadAgentCheckpoint]` and
`Scoped[SaveAgentCheckpoint]`. Canon opens a short transaction per call, so
a completed checkpoint survives cancellation of the surrounding stream.
Set `TEST_POSTGRES_URI` to run the checkpoint integration test locally.
Canon creates and removes a separate schema in that test database.

`src/backend/features/session/presentation/socket.py` declares `session_socket` with
its path and the origin and sign-in checks. The handlers live next to it in `streams/`:

- `namespace.py` declares `session_namespace` with its stream and method handlers.
- `schema.py` defines method and stream parameters.
- `events.py` defines the event payloads using `Schema` and camelCase wire names.
- `stream.py`, `mapper.py`, and `spotify_export.py` adapt application events and export progress.

`SpotifyExport.validate_and_plan` runs before any Spotify write, so domain errors end
the stream before it changes a playlist. The Spotify client reports retries through a
synchronous hook deep inside an awaited request. `forward_retries_to` keeps the
receiving queue in a `ContextVar`, which reaches the worker task of the export without
passing it through the application layer.

Python modules use absolute imports. Relative imports are reserved for package
exports in `__init__.py`.

The OpenAPI and OpenRPC contracts in `schema/` and the TypeScript RPC client are
generated from `codegen.toml`:

```bash
uv run --package backend fastapi-canon generate --config codegen.toml
uv run --package backend fastapi-canon generate --config codegen.toml --check --diff
```

From `frontend/`, the equivalent commands are `npm run generate:rpc` and
`npm run check:rpc`. Commit the contracts and the generated client in
`frontend/src/api/session-rpc/` together; the CI check rejects stale generated
files.

The frontend keeps one lazily opened socket per tab
(`src/shared/api/session-rpc.ts`) and consumes each stream as a typed async
iterable; an `AbortSignal` cancels a stream. Streams are commands, so the
client does not reconnect them automatically. `onCredentialsExpired` renews the
session cookie once after a refused handshake, before any stream is opened.

### platform

- **Database** — async PostgreSQL via `asyncpg` + SQLModel ORM + Alembic migrations.
  Deployments and Compose set `DB_URI`; Canon selects `asyncpg` for a plain
  `postgresql://` URI. The local default lets tests and codegen import the app
  without configuration.
- **Storage** — S3-compatible object storage via `obstore` (SeaweedFS locally). Images
  are uploaded to a stash per user, because a session may not exist yet, and move into
  the session once a message references them.
- **DI** — `dishka` async container with per-request scoping

### running

```bash
uv run backend        # starts uvicorn on the configured port
```

Requires environment variables defined in settings modules (database URL, JWT secret, OAuth credentials, and S3 config).

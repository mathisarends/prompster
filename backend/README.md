## backend package

FastAPI application that exposes the Prompster API, wires all features together via dependency injection, and bridges the frontend with the `agent` package.

Encapsulates:

- HTTP API under `/api/v1` with `dishka` DI container
- Google OAuth 2.0 authentication + JWT session management
- Persistent chat sessions with tool-call history (PostgreSQL via SQLModel / asyncpg)
- File storage for generated assets (S3 via obstore)
- Spotify integration (OAuth token management, playlist creation)
- PDF playlist deck generation (Typst + QR codes)
- Streaming agent runs over typed Canon server-sent events

### features

| Feature | Responsibility |
|---|---|
| `auth` | Google OAuth flow, JWT issuance & refresh, cookie handling |
| `session` | Chat session CRUD, agent run streaming, PDF export |
| `spotify` | Spotify account connection, playlist write-back |
| `user` | User profile read / update |

Each feature registers its routers and providers in `feature.py`.
The app assembles these registrations without making subpackage imports load the HTTP layer.

### architecture checks

Run the workspace policy from the repository root:

```bash
uvx --python 3.14 --from smelt-cli==0.26.0 smelt check --strict-coverage --fail-on warning
```

The commit hook checks staged changes and CI checks the full workspace.
The matching agent skill lives in [`.agents/skills/smelt`](../.agents/skills/smelt).

Each SDK has an owner under `architecture.importers` in [`smelt.yml`](../smelt.yml), so
for example only the spotify feature's infrastructure handles `spotifyify` types.
Fakes for ports that several test modules need live in
[`tests/support/doubles`](tests/support/doubles).

### session streams over WebSocket RPC

Agent runs and Spotify exports are message streams on one authenticated
WebSocket, `/api/v1/sessions/rpc`. A client opens a single socket and
multiplexes every stream over it; each stream names its session in its params.
The channel is declared with `fastapi-canon`'s `RpcChannel` (`namespace="session"`):

| Stream | Params | Events |
|---|---|---|
| `session.send_message` | `SendMessageParams` | `SessionStreamEvent` |
| `session.complete_onboarding` | `CompleteOnboardingParams` | `SessionStreamEvent` |
| `session.export_spotify` | `ExportSpotifyParams` | `SpotifyExportEvent` |

`AUTHENTICATED_WEBSOCKET` (`backend.features.auth.presentation.authentication`) admits the handshake: it
checks the `Origin` against the allowed frontend origins (CORS does not cover
WebSockets), reads the access cookie and closes the socket with
`credentials_expired` when that cookie expires. Refused handshakes answer 401 or
403. Params are validated when a stream opens (`invalid_params`). Canon ends a
stream with `complete: true`, or with `complete: false` and the declared problem
(`raises=`, reusing the HTTP `Error` declarations); undeclared failures become a
generic internal error. Each message stream gets its own Dishka request scope,
so a stream holds one transaction until it ends; cancelling it closes the
application stream and cancels pending export tasks before the scope is
released. The integration uses `fastapi-canon[websockets]`.

The stream code lives in `src/backend/features/session/presentation/streams/`:

- `router.py` declares the `session` channel and mounts it on `session_rpc_router`.
- `events.py` defines the event payloads using `Schema` and camelCase wire names.
- `stream.py`, `mappers.py`, and `spotify_export.py` adapt application events and export progress.

Python modules use absolute imports. Relative imports are reserved for package
exports in `__init__.py`.

The OpenAPI and OpenRPC contracts in `schema/` and the TypeScript RPC client are
generated from `codegen.toml`:

```bash
uv run --package backend fastapi-canon generate --config codegen.toml
uv run --package backend fastapi-canon generate --config codegen.toml --check
```

From `frontend/`, the equivalent commands are `npm run generate:rpc` and
`npm run check:rpc`. Commit the contracts and the generated client in
`frontend/src/api/session-rpc/` together; the CI check rejects stale generated
files. The frontend keeps one lazily opened socket per tab
(`src/shared/api/session-rpc.ts`) and consumes each stream as a typed async
iterable; an `AbortSignal` cancels a stream. Streams are commands, so the
client does not reconnect them automatically; a refused handshake renews the
session cookie once and retries on a new socket.

### platform

- **Database** — async PostgreSQL via `asyncpg` + SQLModel ORM + Alembic migrations
- **Storage** — S3-compatible object storage via `obstore` (SeaweedFS locally)
- **DI** — `dishka` async container with per-request scoping

### running

```bash
uv run backend        # starts uvicorn on the configured port
```

Requires environment variables defined in settings modules (database URL, JWT secret, OAuth credentials, and S3 config).

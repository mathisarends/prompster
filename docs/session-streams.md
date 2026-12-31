# Session streams

[Back to the backend](../backend/README.md)

Agent turns and Spotify exports stream over one WebSocket, `/api/v1/sessions/rpc`. A browser tab opens a single socket for all its streams, and each stream names its session in its params. The handlers are in [`routers/streams.py`](../backend/src/backend/features/session/presentation/routers/streams.py), and [`schema/`](../schema) holds the generated contract.

## How a turn runs

1. `session.send_message` or `session.complete_onboarding` queues a turn in `session_runs`. A session has at most one.
2. The worker claims the turn atomically, renews its lease and appends events to Redis. The API streams them to the browser.
3. The turn outlives its socket. `session.watch_run` rejoins it from its first update.
4. The turn is stored once, at its end. Until then only its message is stored. `Session.adopt_edits_made_during_turn` keeps what the user renamed, starred or added meanwhile.

`session.stop_run` ends a turn at once and cancels its current step. `session.pause_run` waits for the current step, and `session.resume_run` continues. Without a running turn they do nothing. The stream reports what they changed.

## Sign-in and errors

The socket checks the origin before it reads the access cookie, because browsers send cookies on cross-site handshakes and CORS does not cover WebSockets. A missing or foreign origin gets 403, a missing, invalid or expired credential 401. When the access token expires, an open socket closes with `credentials_expired`.

Invalid params end a stream with `validation_error`. A declared error ends it with `complete: false` and the problem in `error.data.problem`. Anything else is JSON-RPC error `-32603` with `data.code = "internal_error"` and no problem details.

Declare errors that all operations share on the namespaced router. On the router that owns the socket, `raises=` would also promise them for the handshake.

Streams are commands, so the client does not reconnect them.

## Database and cancellation

Nothing holds a database connection while the model or Spotify works. `Turn` and `SpotifyExport` load in one `UnitOfWork` block and save in another, each one transaction. Checkpoints open their own, so a completed one survives a cancelled turn.

Each stream has its own Dishka request scope. Cancelling it closes the application stream and its pending export tasks before the scope is released.

A playlist that already exceeds the track limit in storage is invalid data, not a user error. Only a change that would exceed the limit reports a conflict.

## Spotify export

`SpotifyExport.validate_and_plan` runs before any write, so a domain error ends the stream before a playlist changes. The Spotify client reports retries through a synchronous hook deep inside a request. `forward_retries_to` keeps the receiving queue in a `ContextVar`, which reaches the export's task without passing through the application layer.

from collections.abc import AsyncIterator

from fastapi_canon import Inject, Router, WebSocket

from backend.features.auth.presentation import allowed_origin, signed_in
from backend.features.session.application import (
    RunCommand,
    SpotifyExport,
    Turns,
)
from backend.features.session.presentation.errors import (
    INVALID_IMAGE_ATTACHMENT_ERROR,
    INVALID_SESSION_PHASE_TRANSITION_ERROR,
    NO_CURRENT_ASSISTANT_MESSAGE_ERROR,
    NO_PENDING_TOOL_CALL_SEQUENCE_ERROR,
    PENDING_TOOL_CALLS_ERROR,
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    SESSION_ACCESS_DENIED_ERROR,
    SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR,
    SESSION_NOT_FOUND_ERROR,
    SESSION_PLAYLIST_EMPTY_ERROR,
    SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR,
    SESSION_RUN_FAILED_ERROR,
    SESSION_RUN_IN_PROGRESS_ERROR,
    SESSION_RUN_INTERRUPTED_ERROR,
    TOOL_CALL_ALREADY_RESOLVED_ERROR,
    TOOL_CALL_NOT_FOUND_ERROR,
)
from backend.features.session.presentation.event_stream import session_events
from backend.features.session.presentation.mappers.attachments import (
    to_session_image_attachment_references,
    to_session_message_attachments,
)
from backend.features.session.presentation.schemas.streams.events import (
    SessionStreamEvent,
)
from backend.features.session.presentation.schemas.streams.params import (
    CompleteOnboardingParams,
    ExportSpotifyParams,
    SendMessageParams,
    SessionRunParams,
    WatchRunParams,
)
from backend.features.session.presentation.spotify_export import (
    SpotifyExportEvent,
    spotify_export_events,
)
from backend.shared.authentication import AuthenticatedUser

_RUNNING_TURN_ERRORS = (
    SESSION_RUN_FAILED_ERROR,
    SESSION_RUN_INTERRUPTED_ERROR,
    PLAYLIST_TRACK_LIMIT_EXCEEDED_ERROR,
    PLAYLIST_TRACK_NOT_FOUND_ERROR,
    NO_CURRENT_ASSISTANT_MESSAGE_ERROR,
    NO_PENDING_TOOL_CALL_SEQUENCE_ERROR,
    TOOL_CALL_ALREADY_RESOLVED_ERROR,
    TOOL_CALL_NOT_FOUND_ERROR,
)
_AGENT_RUN_ERRORS = (SESSION_RUN_IN_PROGRESS_ERROR, *_RUNNING_TURN_ERRORS)

session = Router(
    namespace="session",
    raises=[SESSION_NOT_FOUND_ERROR, SESSION_ACCESS_DENIED_ERROR],
)


@session.ws.stream(
    summary="Send a message and stream the resulting session updates.",
    raises=(
        PENDING_TOOL_CALLS_ERROR,
        INVALID_IMAGE_ATTACHMENT_ERROR,
        *_AGENT_RUN_ERRORS,
    ),
)
async def send_message(
    params: SendMessageParams,
    current_user: Inject[AuthenticatedUser],
    turns: Inject[Turns],
) -> AsyncIterator[SessionStreamEvent]:
    events = turns.send_message(
        session_id=params.session_id,
        user_id=current_user.id,
        content=params.content,
        model_id=params.model_id,
        attachments=to_session_message_attachments(params.attachments),
        image_attachments=to_session_image_attachment_references(
            params.image_attachments
        ),
    )
    async for event in session_events(events):
        yield event


@session.ws.stream(
    summary="Complete onboarding and stream the resulting session updates.",
    raises=(
        INVALID_SESSION_PHASE_TRANSITION_ERROR,
        *_AGENT_RUN_ERRORS,
    ),
)
async def complete_onboarding(
    params: CompleteOnboardingParams,
    current_user: Inject[AuthenticatedUser],
    turns: Inject[Turns],
) -> AsyncIterator[SessionStreamEvent]:
    events = turns.complete_onboarding(
        session_id=params.session_id,
        user_id=current_user.id,
        model_id=params.model_id,
    )
    async for event in session_events(events):
        yield event


@session.ws.stream(
    summary="Stream a queued or running turn from its first update.",
    raises=_RUNNING_TURN_ERRORS,
)
async def watch_run(
    params: WatchRunParams,
    current_user: Inject[AuthenticatedUser],
    turns: Inject[Turns],
) -> AsyncIterator[SessionStreamEvent]:
    events = turns.watch(
        session_id=params.session_id,
        user_id=current_user.id,
        run_id=params.run_id,
    )
    async for event in session_events(events):
        yield event


@session.ws.stream(
    summary="Export the session playlist with retry updates and the final playlist.",
    raises=(
        SESSION_PLAYLIST_EMPTY_ERROR,
        SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS_ERROR,
        SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION_ERROR,
    ),
)
async def export_spotify(
    params: ExportSpotifyParams,
    current_user: Inject[AuthenticatedUser],
    exporter: Inject[SpotifyExport],
) -> AsyncIterator[SpotifyExportEvent]:
    events = spotify_export_events(
        exporter, session_id=params.session_id, user_id=current_user.id
    )
    async for event in events:
        yield event


@session.ws.method(
    summary="Stop the running turn now, cancelling its current step.",
    idempotent=True,
)
async def stop_run(
    params: SessionRunParams,
    current_user: Inject[AuthenticatedUser],
    turns: Inject[Turns],
) -> None:
    await turns.control(
        session_id=params.session_id,
        user_id=current_user.id,
        command=RunCommand.STOP,
    )


@session.ws.method(summary="Pause the running turn once its current step ends.")
async def pause_run(
    params: SessionRunParams,
    current_user: Inject[AuthenticatedUser],
    turns: Inject[Turns],
) -> None:
    await turns.control(
        session_id=params.session_id,
        user_id=current_user.id,
        command=RunCommand.PAUSE,
    )


@session.ws.method(summary="Resume a paused turn.")
async def resume_run(
    params: SessionRunParams,
    current_user: Inject[AuthenticatedUser],
    turns: Inject[Turns],
) -> None:
    await turns.control(
        session_id=params.session_id,
        user_id=current_user.id,
        command=RunCommand.RESUME,
    )


router = Router(
    websocket=WebSocket(
        "/sessions/rpc",
        name="session_rpc",
        summary="Session message streams.",
        requires=allowed_origin & signed_in,
    ),
    include=[session],
)

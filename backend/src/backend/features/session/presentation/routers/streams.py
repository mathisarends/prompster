from collections.abc import AsyncIterator

from fastapi_canon import Inject, Router

from backend.features.session.application import (
    RunCommand,
    SpotifyExport,
    Turns,
)
from backend.features.session.presentation import errors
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
from backend.features.session.presentation.schemas.streams.spotify_export import (
    SpotifyExportEvent,
)
from backend.features.session.presentation.spotify_export import spotify_export_events
from backend.shared.authentication import AuthenticatedUser

_RUNNING_TURN_ERRORS = (
    errors.SESSION_RUN_FAILED,
    errors.SESSION_RUN_INTERRUPTED,
    errors.PLAYLIST_TRACK_LIMIT_EXCEEDED,
    errors.PLAYLIST_TRACK_NOT_FOUND,
    errors.NO_CURRENT_ASSISTANT_MESSAGE,
    errors.NO_PENDING_TOOL_CALL_SEQUENCE,
    errors.TOOL_CALL_ALREADY_RESOLVED,
    errors.TOOL_CALL_NOT_FOUND,
)
_AGENT_RUN_ERRORS = (errors.SESSION_RUN_IN_PROGRESS, *_RUNNING_TURN_ERRORS)

router = Router(
    namespace="session",
    raises=[errors.SESSION_NOT_FOUND, errors.SESSION_ACCESS_DENIED],
)


@router.ws.stream(
    summary="Send a message and stream the resulting session updates.",
    raises=(
        errors.PENDING_TOOL_CALLS,
        errors.INVALID_IMAGE_ATTACHMENT,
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


@router.ws.stream(
    summary="Complete onboarding and stream the resulting session updates.",
    raises=(
        errors.INVALID_SESSION_PHASE_TRANSITION,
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


@router.ws.stream(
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


@router.ws.stream(
    summary="Export the session playlist with retry updates and the final playlist.",
    raises=(
        errors.SESSION_PLAYLIST_EMPTY,
        errors.SESSION_PLAYLIST_MISSING_SPOTIFY_TRACKS,
        errors.SESSION_EXPORT_REQUIRES_SPOTIFY_CONNECTION,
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


@router.ws.method(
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


@router.ws.method(summary="Pause the running turn once its current step ends.")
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


@router.ws.method(summary="Resume a paused turn.")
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
